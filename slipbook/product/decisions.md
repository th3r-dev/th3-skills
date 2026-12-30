# Decisions

The user picked the layout (cards, big amount) and the colours (white, black, blue, red for money out) on 2026-12-30. The rest was decided by the agent and can be changed.

| Question | Chosen | Instead of | Why |
|---|---|---|---|
| Where parts come from | shadcn/ui on Base UI, copied into `web/src/components/ui` | hand-written parts; a closed library | Keyboard, focus and dialogs are already solved, and the code stays ours to restyle |
| Which shadcn base | Base UI | Radix | The page forbids injected styles; the parts used here run under that rule unchanged |
| What stays hand-made | Month bars, logo, the slip on the cover, and four plain buttons that hold a whole row or picture (bill, slip, name, slip photo) | shadcn's chart (Recharts); its button | Six pairs of bars are buttons that also pick the month; the library button is made for a short label |
| How it is built | React and Vite, to static files | A server-rendered framework | The same free hosting; no server work per page view |
| One screen or a dashboard with a side menu | One screen, work opens in a side panel | Sidebar with sections | Three jobs, one list; a menu would add a press to each |
| The list | A table, one line per bill | Cards grouped by day | 12 bills fit where 8 did |
| Totals of six months | Added up by the database once, then on the device | Asked again after each save | Stays inside the free daily limit |
| Name | Slipbook, สมุดสลิป | "Bills" | Says slip and ledger in both languages. Not checked as a trademark |
| Brand colour | The approved blue `#0b5a94` | A new colour | It was only on links; now it is the cover, the mark and money in |
| Typeface | Anuphan, served from the site | System font | Thai and Latin drawn together; one family |
| Language of the files | The one chosen in the app, down to file name, sheet name, bank names and dates (2569 in Thai) | A separate choice in the download menu | One switch to learn; change it, then download again |
| PDF layout | A bank statement's: who made it, the period, totals, then the lines | The plain table it was | The reader already knows how to read one. No running balance, because the app doesn't know the balance in the bank |
| Finding a slip | The same search field takes a name or a reference (slip, Ref. 1, Ref. 2), spaces ignored | A second field | One place to look. When this month has none, one press looks in all dates |
| Look of the Excel sheet | The house document style from the documentation skill (picked by the user) | Slipbook's blue | The same look as the team's other documents. Headings are on row 5, below the title and totals |
