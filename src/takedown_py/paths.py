"""Portable path resolver for takedownverse."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "takedowndata"
FORENSICS_DIR = Path("C:/dev/sports-forensics/studies/21-mma-32yr-evolution/data")
