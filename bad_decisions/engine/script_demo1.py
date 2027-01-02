"""Demo 1 "Act Natural": who says what, when (seconds). line: (who, words, temporary voice, speed, start)"""
LINES = dict(
    f1=("finn", "Gaz! Did the landlord call?", "bm_fable", 1.12, .55), g1=("gaz", "Yeah. I told him you died.", "bm_lewis", .84, 3.75), f2=("finn", "You told him I died?!", "bm_fable", 1.10, 6.15),
    g2=("gaz", "He took it really well.", "bm_lewis", .84, 7.95), f3=("finn", "That's him!", "bm_fable", 1.15, 10.95), g3=("gaz", "Act natural.", "bm_lewis", .80, 12.75))
KNOCKS, THUD, CRUNCH, END = (9.95, 10.13, 10.31), 15.02, 16.20, 17.2
SHOTS = [(0, "two"), (2.85, "gaz"), (6.02, "finn"), (7.72, "two"), (10.72, "finn"), (12.35, "wide")]
