from itertools import combinations
from math import ceil, isfinite
from time import monotonic

from ortools.sat.python import cp_model

from .data import HARI, Rencana, kalender


class TidakAdaSolusi(ValueError):
    pass


class WaktuHabis(ValueError):
    pass


def pilihan_dasar(data):
    hari = kalender(data.bulan)
    histori = data.histori
    sabtu_lalu = {i for d, p in histori.dasar.items() if d.weekday() == 5 for i in p}
    terlarang = {(i, d.day) for d, p in histori.dasar.items() for i in p}
    pasangan = [p for p in combinations(sorted(data.orang), 2) if p not in histori.pasangan
                and data.orang[p[0]]["tingkat"] != data.orang[p[1]]["tingkat"]]
    pilihan = {}
    for d in hari:
        if len({data.orang[i]["tingkat"] for i in data.tersedia[d]}) < 2:
            raise TidakAdaSolusi(f"{d}: petugas tersedia sepanjang shift tidak mencakup dua tingkat berbeda.")
        if d in histori.lintas:
            a, b = histori.lintas[d]
            if data.orang[a]["tingkat"] == data.orang[b]["tingkat"]:
                raise TidakAdaSolusi(f"{d}: kedua petugas dasar Kamis bawaan kini setingkat.")
            continue
        if d.weekday() == 3 and d - 5 * HARI >= data.bulan:
            continue  # Dua kursinya ditentukan variabel shift Sabtu.
        boleh = set(data.tersedia[d])
        tanggal = [d]
        if d.weekday() == 5:
            boleh -= sabtu_lalu
            if d + 5 * HARI in data.tersedia:
                tanggal.append(d + 5 * HARI)
        for kamis, p in histori.lintas.items():
            if kamis - 5 * HARI < d < kamis:
                boleh.difference_update(p)
        pilihan[d] = [p for p in pasangan if all(i in boleh and all((i, t.day) not in terlarang for t in tanggal) for i in p)]
        if not pilihan[d]:
            raise TidakAdaSolusi(f"{d}: tidak ada pasangan yang memenuhi ketersediaan, tingkat, dan rotasi dasar.")
    return pilihan


def pencocokan_awal(pilihan):
    # Mulai dengan pasangan yang dapat mengisi banyak tanggal; model lengkap tetap tersedia.
    frekuensi = {}
    for opsi in pilihan.values():
        for p in opsi:
            frekuensi[p] = frekuensi.get(p, 0) + 1
    terpakai, pasangan = set(), set()
    for p in sorted(frekuensi, key=lambda p: (-frekuensi[p], p)):
        if not terpakai.intersection(p):
            terpakai.update(p)
            pasangan.add(p)
    return pasangan


def cari(data, pilihan, batas, tetap=None):
    model = cp_model.CpModel()
    hari = kalender(data.bulan)
    orang = sorted(data.orang)
    dipakai = {}
    dasar = {}
    for d in hari:
        if d in data.histori.lintas:
            dasar[d] = {i: int(i in data.histori.lintas[d]) for i in orang}
        elif d not in pilihan:
            dasar[d] = dasar[d - 5 * HARI]
        else:
            kursi = {i: [] for i in orang}
            opsi = []
            for p in pilihan[d]:
                if tetap is not None and p not in tetap:
                    continue
                x = model.new_bool_var("")
                opsi.append(x)
                for i in p:
                    kursi[i].append(x)
                if tetap is None:
                    if p not in dipakai:
                        dipakai[p] = model.new_bool_var("")
                    model.add_implication(x, dipakai[p])
            model.add_exactly_one(opsi)
            dasar[d] = {}
            for i, xs in kursi.items():
                if len(xs) > 1:
                    ada = model.new_bool_var("")
                    model.add(ada == sum(xs))
                    dasar[d][i] = ada
                else:
                    dasar[d][i] = xs[0] if xs else 0
    for i in orang:
        model.add_at_most_one(b for p, b in dipakai.items() if i in p)
        model.add(sum(dasar[d][i] for d in hari if d.weekday() == 5) <= 1)
        for d in hari:
            if d.weekday() == 5:
                for jeda in range(1, 5):
                    if d + jeda * HARI in dasar:
                        model.add(dasar[d][i] + dasar[d + jeda * HARI][i] <= 1)

    berlaku = {}
    for d in hari:
        if d.weekday() != 3 or (d not in data.histori.lintas and d - 5 * HARI < data.bulan):
            berlaku[d] = dasar[d]
            continue
        baris = {}
        tingkat = {}
        for i in orang:
            if i not in data.tersedia[d]:
                baris[i] = 0
            else:
                x = model.new_bool_var("")
                baris[i] = x
                model.add(x >= dasar[d][i])
                tingkat.setdefault(data.orang[i]["tingkat"], []).append(x)
        model.add(sum(baris.values()) == 2)
        for sama in tingkat.values():
            model.add_at_most_one(sama)
        berlaku[d] = baris

    kandidat = set.union(*data.tersedia.values())
    bawah, atas = 2 * len(hari) // len(kandidat), ceil(2 * len(hari) / len(kandidat))
    beban, jarak = [], []
    for i in kandidat:
        tugas = [berlaku[d][i] for d in hari]
        selisih = model.new_int_var(0, len(hari), "")
        model.add_max_equality(selisih, [0, bawah - sum(tugas), sum(tugas) - atas])
        beban.append(selisih)
        for j in range(3, len(hari)):
            rapat = model.new_int_var(0, 3, "")
            model.add_max_equality(rapat, [0, sum(tugas[j-3:j+1]) - 1])
            jarak.append(rapat)
    model.minimize((3 * len(jarak) + 1) * sum(beban) + sum(jarak))
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 4
    solver.parameters.max_time_in_seconds = max(0, batas - monotonic())
    status = solver.solve(model)
    if status == cp_model.MODEL_INVALID:
        raise RuntimeError(f"Model CP-SAT tidak valid: {model.validate()}")
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None, status

    def baca(tabel):
        return {d: data.peran(i for i in orang if solver.value(baris[i])) for d, baris in tabel.items()}
    dasar, berlaku = baca(dasar), baca(berlaku)
    rencana = Rencana(
        {p for d, p in dasar.items() if d not in data.histori.lintas}, dasar, berlaku,
        {d + 5 * HARI: p for d, p in dasar.items() if d.weekday() == 5},
        solver.objective_value == 0 or (tetap is None and status == cp_model.OPTIMAL),
    )
    return (rencana, solver.objective_value), status


def susun(data, detik):
    if not isfinite(detik) or detik <= 0:
        raise ValueError("Batas waktu harus angka positif dan berhingga.")
    pilihan = pilihan_dasar(data)
    mulai = monotonic()
    cepat, _ = cari(data, pilihan, mulai + min(4, detik * 0.35), pencocokan_awal(pilihan))
    if cepat and cepat[0].optimal:
        return cepat[0]
    lengkap, status = cari(data, pilihan, mulai + detik)
    if lengkap and (not cepat or lengkap[1] <= cepat[1]):
        return lengkap[0]
    if cepat:
        return cepat[0]
    if status == cp_model.INFEASIBLE:
        sabtu = [d for d in pilihan if d.weekday() == 5]
        kandidat = {i for d in sabtu for p in pilihan[d] for i in p}
        if len(kandidat) < 2 * len(sabtu):
            raise TidakAdaSolusi(f"CP-SAT: {len(sabtu)} Sabtu memerlukan {2 * len(sabtu)} petugas dasar "
                                 f"berbeda, tetapi hanya {len(kandidat)} memenuhi syarat Sabtu.")
        raise TidakAdaSolusi("CP-SAT membuktikan tidak ada kombinasi pasangan tetap dan shift yang memenuhi semua aturan.")
    raise WaktuHabis("Batas waktu tercapai sebelum solusi sah ditemukan.")
