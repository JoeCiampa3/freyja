"""Run every script of the package in order. Entry point: python run_all.py"""
import runpy

for name in ("controller_reads", "kin_error", "sensitivity", "contact_force", "bus_load", "failures", "totals", "score", "figure", "deliverables"):
    runpy.run_module(name, run_name="__main__")
