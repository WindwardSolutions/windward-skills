# Split one giant chat into one chat per job

One chat that holds fuel, payroll and 1099s carries all of it with every message. After a split, each job has its own chat and carries only what it needs.

Every message in the giant chat is a big one, so use as few as you can: one plan to approve, then all the files at once.

## 1. Change list first
Ask: "Do you have a saved list of everything Claude changed in here?" If not, make it before splitting, because a split can lose small details. Name it `Change list YYYY-MM-DD.txt`: number each change with what was changed, where, before, after, why, and whether it was seen afterward. Write "not known" where the chat doesn't show it. Only look. Change nothing. For hundreds of changes, use code and a spreadsheet, and show the count, not every row.

## 2. Show the plan
Go back through the chat from the first message and list the jobs you find:

| Job | Where it stands | New chat? |
|---|---|---|
| Fuel | 1 not sure, 1 waiting for your OK | Yes |
| ... | finished | No, goes in Finished jobs |

Use their words for the jobs, seven at most. Say which job has to finish before another, such as fuel before payroll. If you can't see part of the chat, name the jobs that may be missing something. Before showing a miles, stop, truck or driver fix as finished, ask with the plan: "Does this change anyone's pay?" Ask about all such fixes together.

Ask: "Does this split look right?" and wait.

## 3. Write all the files together
- One wrap-up file for each open job, using the layout and rules in `SKILL.md`. Put only that job in it.
- One `Finished jobs.txt` for the rest: job, what was entered or changed, where, exact figures.
- A step, rule or open question that matters to two jobs goes in both files, with "Also affects: [job]".
- An entry or change goes under ALREADY DONE in one file only, the job it belongs to. If another job needs to know, mention it under FIGURES TO KEEP with "done under [job]".
- A miles or route fix whose pay question isn't answered: the fix stays in `Finished jobs.txt` or its own job, marked "Pay question open, see Payroll". The question goes under NOT SURE in the Payroll file, with the trip, old and new values and the driver. If there's no Payroll job, make a Payroll file for it. If a settlement for that driver may already be made, say it may need another look. Don't change it.
- If one job waits on another, make that the NEXT STEP or put it at the top of NOT SURE.

## 4. Check nothing fell out
Count, then say the count: every numbered change on the change list is in exactly one file. Every open question, every OK they're waiting to give and every reminder is in at least one. Every miles or route fix has a pay answer, or its question is in Payroll. If a count is off, find the missing one before handing over.

## 5. Hand over
> **Your big chat is now [number] small ones.**
> 1. Download the change list and these files: [names].
> 2. Read "Already done" and "Not sure" in each. Tell me if anything is wrong.
> 3. Start with [job]. Open a new chat in the same project, attach that one file and what it asks for, and say **"Carry on from this."** Name the chat after the job.
> 4. Do the same for the next job when you get to it.
>
> Keep this big chat to look back at, but do new work in the small ones.

## Practice splitting
Say it's made up. Read `practice/split/big_chat.txt` as if it were this chat and do steps 1 to 4, treating the plan as approved. Nobody has answered any question the chat leaves open. Don't open `practice/split/ANSWER_KEY.txt` until the files are written. Compare and report every miss plainly.
