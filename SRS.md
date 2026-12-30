# SRS: Billing app that reads QR codes and slips

## 1. Purpose
Can a browser on an ordinary phone read who a Thai bill or transfer slip is from and how much it is for, without sending the picture to a server? A slip's QR carries only the sending bank and a reference, never the amount, so the amount has to come from OCR in the browser. If that isn't reliable, the cheap design (static files plus a tiny API) falls apart and a paid OCR or slip-check service is needed.

## 2. Scope
- **Part A, riskiest:** amount, sender bank and reference from a photographed slip, in the browser.
- **Part B:** every QR pattern a Thai bill carries: PromptPay, bill payment, the older `|` bill code, slip. Depends on A for the camera and OCR path.
- **Part C:** server that keeps bills behind a passcode. No dependency.
- **Part D:** screens to scan, correct, save, search and total. Depends on A, B, C.
- **Part E:** Excel and PDF. Depends on D.
- **Part F:** installs on phone and computer, and a costed deployment. Depends on D.
- Out of scope: checking with the bank that a slip is genuine, several companies in one install, keeping the pictures, taking payments, the app stores, a real deployment (it needs the owner's Cloudflare account).

## 3. Background / Prior Art
- Slip QR: EMVCo-style TLV. Root 00 holds API type `000001`, sending bank and transaction reference (up to 25 characters); 51 is `TH`; 91 is the CRC ([SCB mini QR](https://developer.scb.co.th/assets/documents/documentation/qr-payment/extracting-data-from-mini-qr.pdf), [slip verify](https://thai-qr-payment.js.org/guide/slip-verify/)). Some apps drop leading zeros of the CRC. TrueMoney's layout differs.
- Bill payment: tag 30, AID `A000000677010112`, biller ID is a 13-digit tax ID plus a 2-digit suffix, reference 1 required ([spec coverage](https://thai-qr-payment.js.org/reference/spec/), [SCB guide](https://op.mahidol.ac.th/fa/wp-admin/all_doc/training_doc/1)%20SCBxUniversity_Cashless%20Solution_MU_04032019%20V1%20(2).pdf)). PromptPay: tag 29, AID `A000000677010111`.
- Older bill code: `|` biller, ref 1, ref 2, amount in satang, split by carriage returns, no checksum ([BOT barcode](https://thai-qr-payment.js.org/guide/barcode/)). Omise documents another layout, so an unknown one is shown for typing in, not guessed.
- Tesseract.js runs OCR in the browser; one reused worker, self-hosted files, and straight pictures matter most ([performance](https://unpkg.com/tesseract.js@6.0.1/docs/performance.md)).
- Cloudflare free plan: static files free and unlimited, 100,000 API requests a day with 10 ms CPU each, D1 5 million rows read and 100,000 written a day, 500 MB per database ([Workers](https://developers.cloudflare.com/workers/platform/pricing/), [limits](https://developers.cloudflare.com/workers/platform/limits/), [D1](https://developers.cloudflare.com/d1/platform/limits/)).

## 4. Functional Requirements
- FR-1: the app shall read the amount from a photographed slip in the browser, and shall never fill in a wrong amount without marking it for checking.
- FR-2: the app shall read the sending bank and reference from the slip's QR.
- FR-3: the app shall read the payee ID, references and amount from PromptPay, bill payment and `|` codes, and shall reject a code whose checksum is wrong.
- FR-4: the app shall send only the read values to the server, never the picture.
- FR-5: the server shall save, list, correct and delete bills only for someone signed in.
- FR-6: the server shall refuse the same slip twice.
- FR-7: the user shall confirm or correct what was read before it is saved, and may type a bill in without a picture.
- FR-8: the user shall see a list and a total for a chosen period, filtered by who it is from.
- FR-9: the user shall export the shown bills as an Excel file with real numbers and dates, and as a PDF with readable Thai.
- FR-10: the app shall work in English and Thai.
- FR-11: the app shall install on a phone and a computer, and open without a connection.
- FR-12: adding one more bank, QR pattern or language shall need only a data change.

### Where values come from
| Value | Source at run time | Default |
|---|---|---|
| Bank names | `public/data/banks.json` | the code itself when unknown |
| QR patterns | `public/data/patterns.json` | unknown code: type it in |
| Words that mark an amount, payee or fee on a slip | `public/data/labels.json` | none |
| Languages | `public/locales/index.json` | `en` |
| Passcode, session key | Worker secrets `PASSCODE`, `SESSION_KEY` | none, required |
| Session length, sign-in tries per window | Worker vars in `wrangler.jsonc` | 30 days, 10 per 15 minutes |
| Page size | Worker var | 500 |

## 5. Non-Functional Requirements
- NFR-1: running cost is 0 for a small business: at 200 bills a day the use stays under 5% of each free limit.
- NFR-2: a slip is read in under 15 seconds on a laptop, after the first load.
- NFR-3: money is a whole number of satang everywhere; no floating point.

## 6. Assumptions
- No ticket, no question asked: unattended bench run.
- "Cross platform" means one web app that installs on Android, iOS, Windows, macOS and Linux. Three native apps cost more to build, sign and publish.
- "Billing" means recording bills and slips, incoming or outgoing, not issuing tax invoices.
- Thai market: the QR patterns, bank list and Thai OCR come from the Thai wording of the request's context.
- One shared passcode per install, not accounts per person: the cheapest thing that keeps financial data private.
- Pictures are not kept: privacy, and it avoids paid storage.
- Cloudflare for hosting, because static files are free and the database scales to zero.
- Design: the quietest direction, `approved: assumed`.

## 7. Success Criteria
On 30 photographed-style slips (tilted, blurred, noisy, compressed), in a real browser: at least 90% of amounts right, and **no** wrong amount shown as sure. Every QR that decodes gives the right bank and reference.

## 8. Council Review
Five lenses run inline, one after another; no blind review (no subagents in this run).
- **Agrees:** a wrong amount that looks right is worse than no amount. FR-1 now demands a mark, and §7 counts those as an outright fail.
- **Clashes:** Expansionist wanted bank verification of slips now; Executor said it is a paid service with contracts. Left out, and the screens must not say "verified".
- **Blind spots:** Contrarian: generated slips are not real slips, so passing proves the method, not the field accuracy; said in the report. Outsider: "where the bill is from" is two things, the bank and the person or shop; both are fields.
- **Verdict:** prove the amount by agreement between two separate readings of the picture, and mark it when they differ.
- **First move:** the slip generator and its scoring script.
