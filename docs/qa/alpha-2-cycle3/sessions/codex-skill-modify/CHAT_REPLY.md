Fixed [scores.js](<uat>/sessions/codex-skill-modify/project/scores.js) to sum points numerically and rank players from highest to lowest. Ties follow the order players first appear in the CSV.

`node scores.js path/to/scores.csv --remove mia` deletes every row whose player name exactly matches `mia`, saves the CSV with its header intact, and prints the updated rankings.

I tested it on a temporary copy of `scores.csv`. Both Mia rows were removed, and the remaining rankings were Ava 108, Sam 45, and Leo 19. The original CSV was unchanged.