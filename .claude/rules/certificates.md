---
paths:
  - "opl/**/verification/**"
  - "opl/**/certificates/**"
  - "opl/**/scripts/**"
---
# Rules: Certificates and verifiers (Open Problems Lab)

- Floating point may propose; it never certifies. Every number that will be claimed is computed or re-checked in exact arithmetic (integers, `fractions.Fraction`)
- Every computational claim has a certificate file and a short verifier that reads only the certificate and the instance; the verifier shares no code with the solver that found the result
- A second verifier is written separately, from the definition only, in its own folder, ideally by a different method; its README says what it read and what it did not
- Controls in both directions run through the same file reader: instances that must be accepted and instances that must be rejected, including instances that separate the intended notion from its neighbours
- Tamper tests: damaged certificates (dropped lines, flipped signs, truncated proofs) must be rejected
- Encodings are validated by comparing whole model sets or counts with brute force on small sizes
- A search engine rediscovers the known records from scratch before its silence on larger sizes is reported as evidence
- Proof logs (DRAT/RUP, LRAT) are checked by a checker that is not the solver (`tools/certify.py rup`); LP bounds by exact rational certificates (`tools/certify.py lp`)
- Seeds, versions, running times and the machine-independent command for each claim are recorded
