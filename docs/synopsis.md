# Synopsis

From the extracted script and the Japanese Wikipedia article (cast, sexes, ages). `scripts:` lines feed
`tools/batches.py chapters`. nA plays before the stage's battle, nB after it.

## Who is who
- **Fitt**, 15, he. Raised in hiding by the soldier he believes is his father. Prince of the Clan of Light. Casual,
  warm, a bit naive.
- **Rena**, 15, she. His twin. Taken by the demons as a baby and made the Demon King's right hand; freed after stage 9.
  Bright and teasing, with a fear she hides in stage 11. She and Fitt were one soul, so she is the spirits' Second Master.
- **Prim** (Light), **Shura** (Fire), **Marm** (Water), **Silk** (Wind), **Gaia** (Earth): the Five Great Spirits, all
  women. Each makes a pact with Fitt in turn. Marm and Shura bicker; Silk and Marm are possessive of their Master.
- **Mew**, he. A small winged creature the five spirits bless as a new kind of fairy.
- **Father**: a royal guard, wounded in the war, who saved Fitt and lost Rena. Dies in the prologue.
- **Zazan**, the Demon King, wants to return the world to nothingness. **Gelg** is his second-in-command.

## Prologue
scripts: msg/PROLOGUE.json
Twins are born to the king of the Clan of Light. Zazan sends Gelg to drain the humans' magic and wipe out the royal
family. The castle falls; a soldier flees with the babies and loses the girl. Fifteen years later Fitt dreams of a girl
with his own eyes crying for help. On his birthday his dying father tells him who he is.

## Stage 1 to 3: Prim, Shura, Marm
scripts: msg/STAGE1A.json msg/STAGE1B.json msg/STAGE2A.json msg/STAGE2B.json msg/STAGE3A.json msg/STAGE3B.json
Prim appears without being summoned and tests Fitt: he beats the demon Dappa and frees a village. From then on she
calls him Master. At a volcano they meet Shura, who hates pacts, and beat Dabos; at a lake they save Marm.

## Stage 4 and 5: Silk, Gaia
scripts: msg/STAGE4A.json msg/STAGE4B.json msg/STAGE5A.json msg/STAGE5B.json
Silk hides from humans behind a wind barrier; Fitt refuses to hand her to a demon, and she calls him a "good person"
(いいひと, also "someone you fancy"; the title of chapter 4). Marm was the one who failed to see it was Silk's wind, which
Shura throws back at her in 4B. Gaia is saved near death.

## Stage 6 to 8: ruins, Fairy Forest, the brothers
scripts: msg/STAGE6A.json msg/STAGE6B.json msg/STAGE7A.json msg/STAGE7B.json msg/STAGE8A.json msg/STAGE8B.json
In the ruined capital a demon says Fitt smells like Rena, the Demon King's right hand. A hot spring in the Fairy Forest
(Gaia muses about ions), and Mew is saved and blessed. Silk is jealous of Rena. The demons Saou and Uou name Zazan.
The freed sisters Chris and Ceres don't listen.

## Stage 9 and 10: Rena
scripts: msg/STAGE9A.json msg/STAGE9B.json msg/STAGE10A.json msg/STAGE10B.json
Fitt recognises the place from his dream; the demon there is Rena, whose real self asks to be defeated (lines in
parentheses). She wakes in stage 10 and already knows everyone. A spirit explains the twins' single soul. Baran attacks.
Rena reads Fitt's thoughts off his face.

## Stage 11 and 12: bonds, Gelg
scripts: msg/STAGE11A.json msg/STAGE11B.json msg/STAGE12A.json msg/STAGE12B.json
Rena is afraid; each spirit in turn promises to follow her. The night before the castle Fitt thanks every spirit. Gelg
falls.

## Stage 13: the Demon King
scripts: msg/STAGE13A.json msg/STAGE13B.json
Zazan: all things exist in balance, all form breaks. Fitt answers that light and darkness must be the same at heart.
Zazan sleeps and calls him King of Light. The others bicker about who goes travelling.

## Endings
scripts: msg/PRIM_A.json msg/SHURA_A.json msg/MARM_A.json msg/SILUC_A.json msg/GAIA_A.json
One of five love scenes, by the bond built in the after-battle talks. Each stands alone. Prim calls him Fitt again;
Shura thinks he loves Prim; Marm wants to dissolve the pact; Silk wants to stay behind alone; Gaia, closer to rock than
nature, can't pass on life.

## Menus and after-battle talk
scripts: exe/CAMP.json exe/MAIN.json exe/VISUAL.json
CAMP and MAIN are menus, items and enemy names. VISUAL holds the talk after a battle: Fitt's short choices (eight
spaces in front, for the cursor), the full line he then says, and 15 replies from each spirit (Prim, Shura, Marm, Silk,
Gaia, in the order of the file). They appear in any mix, so each must stand on its own.
