# Flow

```mermaid
flowchart TD
  P[picture from camera or file] --> Q{QR or barcode found?}
  Q -- yes --> K{pattern known and checksum right?}
  K -- no --> W1[say why, keep going with OCR]
  K -- payment code --> A{amount in the code?}
  A -- yes --> F[form filled, amount sure]
  A -- no --> O
  K -- slip --> O[OCR twice: as is, and cleaned up]
  Q -- no --> O
  W1 --> O
  O --> S{both readings give the same amount?}
  S -- yes --> F
  S -- no, or one only --> C[form filled, amount marked: check this]
  O -- nothing --> E[form empty, says nothing was read]
  F --> U[user confirms or corrects]
  C --> U
  E --> U
  U --> V{signed in?}
  V -- no --> L[sign in] --> U
  V -- yes --> D{same slip already saved?}
  D -- yes --> R[409: names the first one]
  D -- no --> DB[(D1)]
  DB --> LI[list and total for the period] --> X[Excel] & Y[PDF]
```

Data table: see "Where values come from" in [the spec](work/plans/scan-billing/SRS.md). Constants: EMVCo tag numbers and the CRC-16 polynomial.
Cases: see [the test plan](work/plans/scan-billing/TEST_PLAN.md).
