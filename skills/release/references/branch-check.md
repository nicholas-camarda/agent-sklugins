# Branch check

What people run and what main holds must not drift apart. Run this after `git fetch`, unless the skill that sent you here says not to fetch, with the project's own main branch:

`git for-each-ref --no-merged=origin/main --format='%(ahead-behind:origin/main) %(committerdate:short) %(refname:short)' refs/heads refs/remotes/origin | sort -rn | head -15`

Each line gives the changes main lacks, the changes the branch lacks, the last date and the name. Explain any branch that is far ahead, has fed a build or has other branches growing from it. Squashed or abandoned branches can appear too.

If a build came from work that main lacks, tell the owner the same day in plain words. Bring the two together before any other work except an urgent safety repair, as **One version** in [merge and delivery](software.md) describes.
