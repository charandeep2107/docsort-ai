import sys
from pathlib import Path


def create(path):
    path.mkdir(parents=True, exist_ok=True)
    files = {
        "scan005.txt": "Electricity Bill December 2026\nInvoice amount due 68.90. Payment receipt.",
        "random123.md": "Software engineer resume\nEducation skills work experience",
        "resume-copy.md": "Software engineer resume\nEducation skills work experience",
        "IMG_1234.txt": "Web development certificate 2026\nCertificate of completion awarded for Java internship",
        "college/dbms.txt": "DBMS lecture notes\nCollege exam notes database systems normalization",
        "college/lecture.txt": "Operating Systems lecture notes\nCourse notes on scheduling and memory",
        "preprint.txt": "Research paper on machine learning\nAbstract: neural networks. Methods, results, references.",
        "plan.txt": "Project plan milestones roadmap\nRelease requirements software timeline",
        "bank.csv": "Bank statement transactions\nDate,Account,Balance\n2026-02-01,Demo,250",
        "record.txt": "Patient medical report\nClinical diagnosis prescription treatment",
    }
    for key, value in files.items():
        p = path / key
        p.parent.mkdir(exist_ok=True)
        if not p.exists():
            p.write_text(value)


if __name__ == "__main__":
    create(Path(sys.argv[1] if len(sys.argv) > 1 else "datasets/Demo"))
