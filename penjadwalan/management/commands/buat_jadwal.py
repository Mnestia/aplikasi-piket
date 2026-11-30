import argparse
import json
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from penjadwalan.arsip import buat_versi, versi_bulan_lalu
from penjadwalan.data import HARI, kalender
from penjadwalan.ringkasan import tampilkan
from penjadwalan.solver import TidakAdaSolusi, WaktuHabis


def periode(teks):
    try:
        return date.fromisoformat(teks + "-01")
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Gunakan periode YYYY-MM.") from exc


class Command(BaseCommand):
    help = "Susun, periksa, dan simpan draf jadwal bulanan."

    def add_arguments(self, parser):
        parser.add_argument("bulan", type=periode)
        awal = parser.add_mutually_exclusive_group()
        awal.add_argument("--tanpa-histori", action="store_true")
        awal.add_argument("--histori", type=Path)
        awal.add_argument("--histori-draf", type=int, metavar="VERSI", help="Pilih versi draf bulan lalu dalam mode simulasi.")
        parser.add_argument("--dua-bulan", action="store_true")
        parser.add_argument("--versi-baru", action="store_true")
        parser.add_argument("--batas-detik", type=float, default=20)

    def handle(self, *args, **o):
        try:
            ringkasan = None
            if o["histori"]:
                ringkasan = json.loads(o["histori"].read_text(encoding="utf-8-sig"))
                if not isinstance(ringkasan, dict):
                    raise ValueError("Ringkasan histori harus berupa objek JSON.")
            bulan = o["bulan"]
            with transaction.atomic():
                daftar = [buat_versi(bulan, o["batas_detik"], tanpa=o["tanpa_histori"],
                                     ringkasan=ringkasan, versi_baru=o["versi_baru"], histori_draf=o["histori_draf"])]
                if o["dua_bulan"]:
                    berikut = kalender(bulan)[-1] + HARI
                    sumber = None
                    if settings.MODE_SIMULASI and not versi_bulan_lalu(berikut).filter(status="resmi").exists():
                        sumber = daftar[0].versi
                    daftar.append(buat_versi(berikut, o["batas_detik"], versi_baru=o["versi_baru"], histori_draf=sumber))
            for versi in daftar:
                tampilkan(versi, self.stdout.write)
        except TidakAdaSolusi as exc:
            raise CommandError(f"Terbukti tidak ada solusi. {exc}") from exc
        except WaktuHabis as exc:
            raise CommandError(str(exc)) from exc
        except (ValueError, OSError, OverflowError) as exc:
            raise CommandError(str(exc)) from exc
