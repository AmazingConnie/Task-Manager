# Reflection

NOTE: PA11 is built upon the existing Week 11 drill code. Therefore, the git commit history will contain commits from the drill as well. Additionally, I made a separated review file named REVIEW_PA11.md to prevent the overwriting of the Week 11 review file.

## 1. Where did the plan prevent a problem, and where did a problem get past it?
This plan prevented a problem by clearly explaining everything before I even implemented. I set guardrails on the plan to make sure it was exported to a file, along with the briefs, before it was executed.

During the Week 11 Drill, I made the mistake of having Claude initialize the worktrees for me after approving Claude's plan. While it did not work on the features in parallel, the trees it initialized were hard to work with since they were not properly named. I also forgot to ask Claude to export the briefs before approving the plan. I did not export the Drill 11 Plan to a file either.

In my PA11 plan, Claude listed everything thoroughly including an ownership table, a step-by-step guide on operating the orchestrator and the builders, how to merge the features and how to verify that all tests passed. Claude also implemented guidelines from CLAUDE.md in its PA11 plan to make sure the builders don't ask the user if they can edit a file or code outside of its scope.

A problem that got past it was that I did not ask Claude on how to validate the rules in its plan. Instead, I passed this responsibility to the validator agent. Unfortunately, Claude did not mark the rules using the PASS, GAP, FAIL criteria on its first run using the validator and writing REVIEW_PA11.md. Instead, it used a Met / Not Met criteria for each rule, which was very vague. I had to ask Claude to regrade the rules using the correct criteria on its second run using the validator and writing REVIEW_PA11.md.

## 2. Compare this run with how you would build the same feature with one Claude Code session. Consider total time, how much you had to step in, and token use (/cost or your plan's usage page).
If I had to run this same feature with one Claude Code session, it would have led to Claude making a lot errors and burning up a lot of context tokens. Debugging the feature with Claude in one session would have taken hours and would have done more harm than good to my project.

My orchestrator, which was my longest session, had an estimated cost of $5.27 for the total duration of 11 minutes. In comparison, my Claude Code session for implementing the calendar report endpoint had an estimated cost of $0.3956. My other Claude Code session for implementing the iCal endpoint has an estimated cost of $0.57. 

In my orchestrator session, I had to repeatedly step in to revise Claude's plans. I also had to hit escape whenever I asked a vague question. For example, when I reopened the session and asked Claude about security rules, it did not have any idea what I was talking about. This was because I had not pointed to either of the two briefs, the plan or the review file. As a result, it burned a lot of tokens trying to scan many files to find the security rules I was looking. However, I interrupted the session while it was scanning to prevent even more tokens and context pollution from happening.

## 3. For which kinds of features would you use this pipeline again, and when would you not?
I would use this pipeline again when working on features that involving crafting multiple services and adding endpoints to them, like this project. This pipeline helps isolate the addition of new features by isolating them in worktrees, defining which team member owns which file, and being able to merge the features once everything has been finished. This prevents context pollution and costly mistakes,

I would not use this pipeline when I am working on implementing only one feature or endpoint. That would involve assigning the creation of the service, the creation of the route, and the implementation of the tests to three different builders. I would have to make multiple worktrees and branches to accomplish this with this pipeline. Doing this would be overly complex and overkill for a single feature. 
