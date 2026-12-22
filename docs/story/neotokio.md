# Neotokio and Mosque

Modules `neotokio_town` and `mosque`, bank CC. The hunt for the lion, the sewer and the lab are in other modules.

**Neotokio**, square `$3D8`, police `$3D9`-`$3DA`, news `$3DB`-`$3DC`, hotel `$3DD`, cabaret `$3DF`, pub `$3E2`, antiques `$3EA`: people of a big town, each with a line or two. A voice at the north end calls for help and leads to the room of the makers, map `$3C7` (`$2B0`). When Ark has drunk in the pub, the guests hear him babble (`COP_SET_TALK_TEXT`).

**The attack.** After Ark has met Beruga (`$167`) the map `$3D8` runs `Neotokio_AttackSceneScript`: a yellow light spreads over the town, and all people flicker and are gone. `$0B9`, and Ark is on map `$094`. From now on nobody is on these maps, and their colours are changed (`Neotokio_FadesPaletteScript`).

**Mosque**, square `$40C`, houses `$40D`-`$412`: everybody waits for Beruga, who shall end death. No flags.
