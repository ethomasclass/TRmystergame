#!/bin/bash
# Render every painted character and build their sheets into prototype/assets/r5p/.
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
cd "$(dirname "$0")/../.."; ROOTW=$(pwd -W)
S=scenes/sprites
ST=${BMC_STYLE:-painted}; OD=painted; SH=r5p; [ "$ST" = ink ] && OD=ink && SH=ink
for c in ${@:-detective otto police worker gent woman}; do
  A=idle,walk,talk; [ "$c" = detective ] && A=idle,walk,examine,talk,notes
  rm -rf $S/out/$OD/$c; mkdir -p $S/out/$OD/$c
  BMC_STYLE=$ST BMC_CHAR=$c "$B" -b -P $S/painted_sprites.py -- --anims $A --out "$ROOTW/$S/out/$OD/$c" 2>&1 | grep -E "Traceback|Error" -A3
  python $S/make_sheets.py game $S/out/$OD/$c $SH $c
done
