# Timesheet JSON

`scripts/manday.py` reads one JSON object. Only `days` is required. The script computes the subtotal per
project and the grand total, so never put totals in the JSON.

## Top level

| Field | Type | Notes |
|---|---|---|
| `maker` | string | ผู้จัดทำ. Also the default `responsible` for every row. |
| `month_label` | string | ประจำเดือน, e.g. `สิงหาคม 2569 (7 - 15 ส.ค. 2569)`. Also the subtitle. |
| `scope` | string | ขอบเขต. Left out of the header when absent. |
| `criteria` | string | เกณฑ์การประเมิน. Default `1 Man-day = 1 ชั่วโมง`. Some timesheets count days (`0.25`, `0.5`); keep the source's rule. |
| `title` | string | Default `Timesheet บันทึกและประเมินงาน (Man-days Evaluation)`. |
| `date` | string | Issue date for the front matter and the first revision row. |
| `version` | string | `vN.n`, only when the user asks for versions. It goes into the file name. |
| `revisions` | array | `{version, date, author, detail, mark}` rows, oldest first. `mark` is `[+]`, `[~]` or `[-]`. Default: one `ฉบับแรก` row when `version` is set, no table when it is not. The last row must carry `version`. |
| `responsible` | string | Fallback owner for rows without one. Default `maker`. |
| `projects` | array | Subtotal order and labels (below). When it is absent, projects are collected from the rows in first-seen order. |
| `days` | array | The table body, one entry per date (below). |

## `projects[]`

| Field | Notes |
|---|---|
| `code` | Matches each row's `project`. A row naming a code that is not listed is an error. |
| `column_label` | Shown in the โปรเจค column. Default `code`. Keep it short (`PA`, `e-Pro`). |
| `subtotal_label` | Shown in the `รวม …` row, the full name (`ระบบตัวอย่าง A (PA)`). |

## `days[]`

| Field | Notes |
|---|---|
| `date` | Shown in the date cell, e.g. `7 ส.ค. 2569`. The cell spans all of the day's rows. |
| `dow` | Thai day of the week under the date (`ศ.`). Parentheses are optional. |
| `date_iso` | `YYYY-MM-DD`. When `dow` is absent the script derives it from this. |
| `rows` | The task lines for that day (below). |

## `days[].rows[]`

| Field | Notes |
|---|---|
| `task` | String or list of lines. A list prints one line each; keep the leading `- `. |
| `project` | A `projects[].code`. |
| `activity` | Work type: ทดสอบ, พัฒนา, เอกสาร, ประสานงาน, จัดเตรียมระบบ, วิเคราะห์, KT. Inferred from the task when the source leaves it blank. |
| `responsible` | Default top-level `responsible`, then `maker`. |
| `manday` | Number >= 0, int or fraction. |
| `note` | String or list, the สถานะ / หมายเหตุ column. |
| `estimated` | `true` when the value was estimated. With no `note`, the column shows `ประเมินเวลา`. |

## Example

```json
{
  "maker": "ทดสอบ นามสมมุติ",
  "month_label": "สิงหาคม 2569 (7 - 8 ส.ค. 2569)",
  "scope": "เฉพาะระบบตัวอย่าง A และ B",
  "date": "09/08/2569",
  "version": "v1.0",
  "projects": [
    {"code": "PA", "subtotal_label": "ระบบตัวอย่าง A (PA)"},
    {"code": "PB", "subtotal_label": "ระบบตัวอย่าง B (PB)"}
  ],
  "days": [
    {"date": "7 ส.ค. 2569", "date_iso": "2026-08-07", "rows": [
      {"task": ["- ทดสอบ API ที่ Dev Environment", "- เตรียมแผน E2E Test"], "project": "PA",
       "activity": "ทดสอบ", "manday": 6},
      {"task": "- สรุปผล Defect", "project": "PB", "activity": "เอกสาร", "manday": 1.5, "estimated": true}
    ]},
    {"date": "8 ส.ค. 2569", "dow": "ส.", "rows": [
      {"task": "- ประสานงานทีม", "project": "PA", "activity": "ประสานงาน", "manday": 0.25}
    ]}
  ]
}
```

This gives `รวม ระบบตัวอย่าง A (PA)` 6.25, `รวม ระบบตัวอย่าง B (PB)` 1.5 and `รวมทั้งสิ้น` 7.75.
