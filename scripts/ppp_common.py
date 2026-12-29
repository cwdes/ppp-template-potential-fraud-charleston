"""Shared loading and normalization for the local PPP extract."""
import csv, re
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "raw" / "ppp_local_240930.csv"
REDACTED = {"Exemption 6", "NOT AVAILABLE", ""}
SOLO = ("Sole Proprietorship", "Independent Contractors", "Self-Employed Individuals")
# First-draw max is 2.5 x monthly payroll, payroll capped at $100k/yr per person -> ~$20,833.
ONE_PERSON_CAP = 20834


def load(path=None):
    return list(csv.DictReader(open(path or DATA, newline="")))


def amt(r):
    return float(r["CurrentApprovalAmount"] or 0)


def jobs(r):
    return int(float(r["JobsReported"] or 0))


def at_cap(r):
    return jobs(r) <= 1 and 20000 <= amt(r) <= ONE_PERSON_CAP


def norm_addr(a):
    a = a.upper()
    a = re.sub(r"[.,#]", " ", a)
    a = re.sub(r"\b(APT|UNIT|STE|SUITE|BLDG|LOT)\s*\S+", "", a)
    a = re.sub(r"\bSTREET\b", "ST", a)
    a = re.sub(r"\bROAD\b", "RD", a)
    a = re.sub(r"\bAVENUE\b", "AVE", a)
    a = re.sub(r"\bDRIVE\b", "DR", a)
    return re.sub(r"\s+", " ", a).strip()


def norm_name(n):
    n = n.upper()
    n = re.sub(r"[^A-Z0-9 ]", " ", n)
    n = re.sub(r"\b(LLC|INC|CORP|CO|LTD|THE|L L C)\b", "", n)
    return re.sub(r"\s+", " ", n).strip()
