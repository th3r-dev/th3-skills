# How people use it

Three jobs, in the order they come up in a shop's day. Each starts from the one screen after sign-in.

```mermaid
flowchart TD
  open([Open the app]) --> book[The book: what is left, the bills, six months]
  book -->|slips to add| pick[Pick, drop or paste pictures]
  pick --> read[Read on this device, one by one]
  read --> one{One picture?}
  one -->|yes| form[Its bill opens, picture beside the amount]
  one -->|no| list[List of slips, each with a state]
  list --> clear{Clear?}
  clear -->|ready| all[Save all ready in one press]
  clear -->|unclear, repeated, a pair| form
  form -->|save| list
  all --> book
  list -->|none left| book
  book -->|who paid?| find[Press a name or type it]
  book -->|month end| month[Press a month] --> file[Download Excel or PDF]
```

| Moment | What the person wants | What the screen does | What it must never do |
|---|---|---|---|
| End of the day, a pile of slips | Be done quickly | Takes every picture at once, saves the clear ones together | Save an unclear amount without a look |
| The same slip twice | Not count it twice | Names the other picture or says it is saved | Store it again |
| A bill and its payment | One line, not two | Shows the pair as one bill with the reason, and a "Keep apart" button | Join them without saying so |
| Interrupted while typing | Come back to it | Keeps the text through a wrong press, a lost connection, a new sign-in | Close over unsaved text |
| Month end | A total and a file | Six months in view, one press to one month | Make them add up by hand |
