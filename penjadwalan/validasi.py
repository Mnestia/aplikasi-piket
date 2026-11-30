from .data import HARI, identitas, kalender


def pelanggaran(data, rencana, *, arsip=False):
    """Audit hasil konkret tanpa memanggil solver atau memakai variabel keputusannya."""
    salah = []
    hari = set(kalender(data.bulan))
    if set(rencana.dasar) != hari or set(rencana.berlaku) != hari:
        return ["Cakupan penugasan dasar/berlaku harus tepat satu shift per tanggal kalender."]
    if set(data.tersedia) != hari:
        return ["Arsip ketersediaan tidak mencakup seluruh tanggal."]

    def formasi(p, orang):
        return (len(p) == 2 and all(i in orang for i in p)
                and orang[p[0]]["tingkat"] > orang[p[1]]["tingkat"])

    bulanan = set()
    terikat = set()
    for p in rencana.pasangan:
        if not formasi(p, data.orang) or terikat.intersection(p):
            salah.append(f"Pasangan tetap atau urutan PA/Anggota tidak sah: {p}.")
        bulanan.add(identitas(p))
        terikat.update(p)
    if bulanan & data.histori.pasangan:
        salah.append("Pasangan bulanan mengulang bulan sebelumnya.")

    digunakan = set()
    sabtu_baru = set()
    sabtu_lama = {i for d, p in data.histori.dasar.items() if d.weekday() == 5 for i in p}
    tanggal_lama = {(i, d.day) for d, p in data.histori.dasar.items() for i in p}
    wajib = {}
    for d in sorted(hari):
        dasar, berlaku = rencana.dasar[d], rencana.berlaku[d]
        if not formasi(dasar, data.orang) or not formasi(berlaku, rencana.orang_berlaku(data, d)):
            salah.append(f"{d}: dua petugas berbeda tingkat dan urutan PA/Anggota wajib dipenuhi.")
        if not set(berlaku) <= data.tersedia[d]:
            salah.append(f"{d}: petugas berlaku berhalangan selama shift.")
        kamis = data.histori.lintas.get(d)
        if kamis is None:
            digunakan.add(identitas(dasar))
            if any((i, d.day) in tanggal_lama for i in dasar):
                salah.append(f"{d}: nomor tanggal penugasan dasar berulang.")
            if d.weekday() == 3:
                kamis = rencana.dasar.get(d - 5 * HARI)
        if kamis is not None:
            if identitas(dasar) != identitas(kamis):
                salah.append(f"{d}: petugas dasar Kamis berbeda dari Sabtu.")
            if not (set(dasar) & data.tersedia[d]) <= set(berlaku):
                salah.append(f"{d}: petugas Kamis yang tersedia ikut diganti.")
        else:
            if not set(dasar) <= data.tersedia[d] and not (arsip and rencana.alasan.get(d)):
                salah.append(f"{d}: pasangan dasar hari biasa berhalangan.")
            if dasar != berlaku and not (arsip and rencana.alasan.get(d)):
                salah.append(f"{d}: perubahan petugas pada hasil penyusunan hari biasa.")
        if arsip and dasar != berlaku and not rencana.alasan.get(d):
            salah.append(f"{d}: penggantian tidak memiliki alasan tersimpan.")
        if d.weekday() == 5:
            if (sabtu_baru | sabtu_lama).intersection(dasar):
                salah.append(f"{d}: kuota atau larangan Sabtu beruntun dilanggar.")
            sabtu_baru.update(dasar)
            wajib[d + 5 * HARI] = identitas(dasar)

    if digunakan != bulanan:
        salah.append("Pasangan bulanan tidak sama dengan pasangan dasar yang dipakai di luar Kamis bawaan.")
    if wajib != {d: identitas(p) for d, p in rencana.kewajiban.items()}:
        salah.append("Kewajiban Kamis tidak cocok dengan seluruh penugasan dasar Sabtu.")
    for sabtu, p in (data.histori.dasar | rencana.dasar).items():
        if sabtu.weekday() == 5:
            for jeda in range(1, 5):
                d = sabtu + jeda * HARI
                if set(p).intersection(rencana.dasar.get(d, ())):
                    salah.append(f"{d}: petugas Sabtu {sabtu} bertugas pada Minggu–Rabu.")
    return salah
