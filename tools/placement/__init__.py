"""Harmonia level 1 (body plans brief 2, memo 136): the parts of a segment placed together inside its real shape.

    rules.py     bodyplan/placement.yaml (placement-rules/1), the distinct contents of each segment, and a content's problem
    space.py     the distance fields of a segment: skin, spine column, cage wall, zones, planes
    bodies.py    rigid bodies: shapes, samples, poses, the mirror image, what a pose rule allows
    solve.py     the search: random starts pushed clear together, then the slack raised by a sequence of linear programs
    verify.py    the verified margins (the envelope oracle and occupancy at 1 mm), the spread check and the proofs
    runs.py      the run files, their keys, the board (bodyplan/PLACEMENT.md) and the command
    draw.py      pictures of a placement in the body

It is separate from tools/bodyplan because that library imports nothing from tools/envelope and reads no cache (CONVENTIONS section 2).
"""
