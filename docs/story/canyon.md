# Canyon

Module `canyon`, bank D0. Maps `$212`-`$21A`. The lion cub Leim has to pass a test, and the hero goes with him. All of it is over with `$162` `FLAG_CANYON_DONE`.

| Map | What Leim does | Flag at the end |
|---|---|---|
| `$212` | not yet there; cacti and an owl talk. The owl stops the hero while `$0A9` is clear | |
| `$213` | two birds attack at the place where he sits; first talk `$127` `FLAG_LEIM_MET`; he walks on, waits below a cliff and leaps over the hero | `$155` `FLAG_LEIM_213_DONE` |
| `$214` | goes ahead after a talk | `$156` `FLAG_LEIM_214_DONE` |
| `$215` | loses the way: a mistake, a fork where the hero is asked, a dead end | `$157` `FLAG_LEIM_215_DONE` |
| `$216` | follows and praises every fight; the stones of the bridge fall behind the one who crosses | `$158` `FLAG_LEIM_216_DONE` |
| `$217` | race to the top of the cliff | `$159` `FLAG_LEIM_217_DONE` |
| `$218` | feels a monster and leaps on | `$128` `FLAG_LEIM_218_DONE` |
| `$219` | throws boulders down from a ledge while the hero fights the old lion | |
| `$21A` | wins the fight above, comes down | `$162` `FLAG_CANYON_DONE` |

On `$213` to `$215` monsters can hit Leim; then the map begins again (`Canyon_LeimCaught213` and the two others).

The old lion cannot be killed: each hit sets his life back, and after the sixth he begs for mercy and opens a way up. There the ground breaks, and the hero falls to `$21A`, where he hears the fight between lion and cub.
