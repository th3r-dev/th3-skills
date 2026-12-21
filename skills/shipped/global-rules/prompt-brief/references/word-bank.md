# Word bank: find the word from what you see or feel

> "learn new words. you can only ask for what you can imagine" ([@poteto](https://x.com/poteto), whose list of twelve
> words started this page)

Read the left column for what the user described. Give them the word, what it means, and the sentence it lets them say.
The bank is a start, not a limit: when nothing fits, search the field for its own word. Design words are in
[`design-words.md`](design-words.md).

## Games

| They describe | The word | What it means | Now they can say |
|---|---|---|---|
| "I pressed jump but it fell" | coyote time | a jump still works for a moment after leaving the ledge | "add 100 ms of coyote time" |
| "I pressed too early, nothing happened" | input buffering | an early press is remembered and used as soon as it can be | "buffer the jump for 100 ms" |
| "hits feel weak" | hitstop | the action freezes for a few frames when a hit lands | "4 frames of hitstop on a heavy hit" |
| "I want that anime punch" | impact frame | one or two stylised, high-contrast frames at the moment of the hit | "one impact frame on the finisher" |
| "it feels dead" | game feel, juice | small reactions to every action: shake, sound, squash, particles | "add juice to the pickup: a squash and a sound" |
| "it moves like a robot" | easing, turn rate limit | speed builds up and dies down; turning has a top speed | "ease in and out, and limit the turn rate" |

## Interfaces

| They describe | The word | What it means | Now they can say |
|---|---|---|---|
| "it feels slow" | perceived latency | how long the wait feels, which is not always how long it is | "cut perceived latency: react within 100 ms" |
| "why wait after I click like" | optimistic UI | show the result at once, and undo it if the server says no | "make the like button optimistic, with rollback" |
| "too much on one screen" | progressive disclosure | show the common part first, the rest when asked | "use progressive disclosure for the advanced settings" |
| "I don't know where to click" | information scent | how well a link hints at what is behind it | "improve the information scent of the menu labels" |
| "the page jumps while loading" | layout shift | things move after they first appear | "reserve the image space, so there is no layout shift" |
| "it searches on every letter" | debounce | wait for a pause before acting | "debounce the search by 300 ms" |

## Systems

| They describe | The word | What it means | Now they can say |
|---|---|---|---|
| "one part broke and everything died" | graceful degradation | when a part fails, the rest keeps working with less | "degrade gracefully when the price feed is down" |
| "it hangs forever" | liveness | something good does happen in the end; it never waits for ever | "guarantee liveness: every job finishes or times out" |
| "two things wait for each other" | deadlock freedom | no group of tasks can block each other for ever | "keep one lock order, so it stays deadlock-free" |
| "I saved it, but still see the old one" | linearizability | each change looks instant, and everyone sees it from then on | "reads after a save must be linearizable" |
| "it sent twice" | idempotency | doing it again changes nothing more | "make the submit idempotent" |
| "it only breaks sometimes" | race condition | the result depends on which part finishes first | "find the race condition; don't add a sleep" |
| "it gets stuck and nobody notices" | watchdog | a timer that acts when progress stops | "add a watchdog: no progress in 10 s, then recover" |

## Proof and logic

| They describe | The word | What it means | Now they can say |
|---|---|---|---|
| "all tests pass", with nothing tested | vacuously true | true only because there was nothing to check | "make sure the check isn't vacuously true" |
| "that old bug came back" | regression test | a test that fails if a fixed problem returns | "add a regression test before the fix" |
| "it fixed the sign, not the problem" | root cause | the first thing that went wrong, not the last thing seen | "find the root cause and show the evidence" |
| "it's better, trust me" | baseline | the measurement taken before the change | "compare it with the baseline" |

Numbers in the last column are starting points to try, not rules.
