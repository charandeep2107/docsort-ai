# Independently authored phrases. Last four per row reserved in pairs.
examples = {
    "Academic notes": "lecture notes database systems|college notes calculus algebra|class notes operating systems|exam study notes syllabus|course lecture revision|DBMS normalization lecture notes|chapter notes biology course|exam revision class notes|lecture chapter on physics|college semester study guide",
    "Certificates": "certificate of achievement|internship certificate awarded|course completion certificate|certification awarded to student|certificate of participation|professional certification training|certificate of excellence|awarded for successful completion|java internship completion certificate|certifies participation in training",
    "Resumes": "resume work experience|curriculum vitae education|resume software engineer|skills education experience|professional summary employment skills|cv resume candidate|experience and education resume|candidate summary qualifications|developer resume skills|employment history curriculum vitae",
    "Research papers": "abstract methods references|research paper machine learning|journal research abstract|doi results discussion|scientific publication references|paper study experiments|research results abstract|peer reviewed journal|abstract neural networks references|research paper data analysis",
    "Projects": "project plan milestones|project proposal software|roadmap tasks sprint|engineering project timeline|release requirements backlog|project management scope|project design roadmap|sprint planning|team project milestones|software requirements specification",
    "Financial documents": "bank statement transactions|income tax return|financial report investment|salary account balance|budget expenses savings|annual financial statement|bank account report|tax statement income|portfolio investment return|transactions and closing balance",
    "Bills and receipts": "electricity bill amount due|payment receipt total|invoice order amount|bill paid total|purchase receipt store|tax invoice payment|phone bill due|receipt purchase price|invoice total due|water bill amount payable",
    "Personal documents": "passport identity personal|birth record family|personal letter|identity card address|personal diary|family travel itinerary|personal identity record|passport travel|address card personal|family letter home",
    "Medical documents": "medical diagnosis patient|hospital prescription dosage|clinical lab test|medical report doctor|patient health treatment|medicine prescription|medical test results|doctor appointment|patient prescription history|hospital clinical diagnosis",
    "Images": "photograph jpg|image png|picture jpeg|photo tif|screenshot webp|image tiff|holiday photograph|image photo png|picture jpg|camera screenshot",
    "Presentations": "slides pptx|presentation deck|keynote slide|presentation agenda|speaker slides|powerpoint presentation|talk slides|presentation pptx|conference slide deck|pitch presentation",
}
labels = list(examples)


def dataset():
    out = {k: ([], []) for k in ["train", "validation", "test"]}
    for cat, line in examples.items():
        for i, text in enumerate(line.split("|")):
            x, y = out["train" if i < 6 else "validation" if i < 8 else "test"]
            x.append(text)
            y.append(cat)
    return out
