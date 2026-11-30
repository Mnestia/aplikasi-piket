from collections import Counter

from .arsip import baca_versi, pastikan_sah
from .data import HARI


def beban_personel(data, r):
    dasar = Counter(i for p in r.dasar.values() for i in p)
    aktual = Counter(i for p in r.berlaku.values() for i in p)
    sabtu = Counter(i for d, p in r.dasar.items() if d.weekday() == 5 for i in p)
    sabtu_aktual = Counter(i for d, p in r.berlaku.items() if d.weekday() == 5 for i in p)
    kandidat = set().union(*data.tersedia.values())
    terikat = {i for p in r.pasangan for i in p}
    return [
        {"id": i, "orang": data.orang[i], "dasar": dasar[i], "aktual": aktual[i],
         "sabtu": sabtu[i], "sabtu_aktual": sabtu_aktual[i], "cadangan": i in kandidat - terikat,
         "nonaktif": i not in kandidat}
        for i in sorted(data.orang)
    ]


def tampilkan(versi, tulis, rincian=False):
    data, r = baca_versi(versi)
    pastikan_sah(data, r, arsip=True)

    def nama(i):
        p = data.orang[i]
        return f"{p['nama_personel']} ({p['nip_nrp']})"

    def petugas(i, orang):
        p = orang[i]
        return f"{p['nama_personel']} ({p['nip_nrp']}), {p['nama']} {p['kelompok']} tingkat {p['tingkat']}"

    def peran(p, orang=data.orang):
        return f"PA Jaga {petugas(p[0], orang)} | Anggota {petugas(p[1], orang)}"

    tulis(f"{data.bulan:%Y-%m} | {versi.get_status_display()} v{versi.versi} | Jadwal sah ditemukan | "
          f"{len(r.dasar)} hari, {2 * len(r.berlaku)} penugasan berlaku, {len(r.pasangan)} pasangan bulanan.")
    tulis(f"Serah terima {data.jam:%H.%M} WIB. Pelanggaran: 0. Pemerataan " +
          ("optimal untuk sasaran solver." if versi.optimal else "belum terbukti optimal."))
    if versi.sumber_histori == "kosong":
        tulis("Tanpa histori: rotasi pasangan, nomor tanggal, Sabtu sebelumnya, jeda dan Kamis bawaan belum dapat diperiksa.")
    else:
        asal = f"v{versi.sebelumnya.versi} ({versi.sebelumnya.get_status_display()})" if versi.sebelumnya_id else "ringkasan impor"
        tulis(f"Histori bulan sebelumnya: {asal}.")
    for p in sorted(r.pasangan):
        tulis("Pasangan bulanan: " + peran(p))
    beban = beban_personel(data, r)
    for baris in beban:
        tulis(f"{nama(baris['id'])}: dasar {baris['dasar']}, berlaku {baris['aktual']}, "
              f"Sabtu dasar {baris['sabtu']}, Sabtu berlaku {baris['sabtu_aktual']}.")
    tulis("Cadangan (kandidat tanpa pasangan bulanan): " +
          (", ".join(nama(b["id"]) for b in beban if b["cadangan"]) or "tidak ada"))
    tulis("Tanpa shift tersedia sepanjang bulan: " +
          (", ".join(nama(b["id"]) for b in beban if b["nonaktif"]) or "tidak ada"))
    beda = [d for d in r.dasar if r.dasar[d] != r.berlaku[d]]
    tulis(f"Perbedaan dasar dan berlaku: {len(beda)} shift.")
    for d in sorted(r.dasar if rincian else beda):
        tulis(f"{d}: dasar {peran(r.dasar[d])}")
        tulis(f"  Berlaku {peran(r.berlaku[d], r.orang_berlaku(data, d))}")
        if d in r.alasan:
            tulis(f"  Alasan: {r.alasan[d]}")
    for d in sorted(data.histori.lintas):
        tulis(f"Kamis bawaan {d - 5 * HARI} -> {d}: {peran(r.dasar[d])}")
    for d, p in sorted(r.kewajiban.items()):
        if d.month != data.bulan.month:
            tulis(f"Kewajiban lintas bulan {d - 5 * HARI} -> {d}: {peran(p)}")
