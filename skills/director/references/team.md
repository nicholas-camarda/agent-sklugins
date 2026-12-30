# Design and save the team

Do this once per project, and again only when the owner asks or the evidence below changes. A lead is a lasting area of responsibility with one workspace. It is not a promise that someone is working.

## Choose the leads

1. List the outcomes the project must deliver and the parts of the code or study that produce them. Look at about two weeks of merged changes to see which parts change together.
2. Give each lead an outcome they can finish and check. The lead who owns the outcome changes every layer it needs in one branch, instead of passing it between leads.
3. Name one owner for every shared part, such as code that several apps use. Shared code without an owner is where the same fault returns. A job that changes a shared rule tests every app that uses it.
4. Keep delivery separate from building. Keep audits and required reviews with someone who did neither. Give each audit a new reviewer and a temporary workspace fixed at the revision under review. Never make an auditor a lead.
5. Use the fewest leads that cover the work. Merge two that nearly always change together. Split one only when its jobs often wait for each other. One person's study may need none.

Test the choice against recent changes. For each, name the lead who would own it. Fix the areas if any has no owner or two.

## Leads are not a headcount

Most leads should be idle at any time. Start with up to four active workers. Add more only for independent work and within approved limits. Two open jobs must not change the same files without an agreed order.

## Save it

After the owner approves, write the leads as the role names in the [project profile](profile.md), in the order to show them, with `Director` first. Each name must equal its Orca workspace name exactly. Describe the area each one owns, including shared parts. Then run `team.py` and fix what it lists.

Without Orca the script cannot check anything. Use the saved names and say that live state is unknown.
