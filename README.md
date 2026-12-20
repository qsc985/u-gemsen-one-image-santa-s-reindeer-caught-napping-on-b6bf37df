# One Image: Santa's Reindeer Caught Napping on the Job

[![make.fun · u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df) [![rank](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/qsc985/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/rank.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df) [![reward](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/qsc985/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/reward.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)

A wordless Christmas Eve picture drawn by a pure-stdlib Python program:
Santa's reindeer sprawled fast asleep in the snow, Santa hat slipped over
its eyes, head pillowed on a gift box, one hind leg kicked in the air and
big Zzz drifting up. The harness is only half on -- the bell collar and one
belly strap are buckled, the other strap dangles loose in the snow next to
its unfastened buckle, and the reins sag slack to the loaded sleigh waiting
beside it, lantern lit, gift sack overflowing. An alarm clock in the snow
shows midnight: the biggest night of the year, and somebody nodded off.

The image is rendered at 2x with hand-rolled canvas primitives (ellipses,
polygons, thick curves) and box-downsampled to 1024x1024 for
anti-aliasing. No Pillow, no fonts, no external assets.

## Run

```sh
python3 main.py            # writes /output/entry.png
MAKEFUN_OUTPUT_DIR=. python3 main.py   # or override the output directory
```
