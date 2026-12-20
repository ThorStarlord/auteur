# Context: Game Design and Systemic Player Experience

Use for game mechanics, progression, encounters, economy, social systems or
player-experience design. Inspect the game's accepted pillars and actual
mechanics; a proposed loop is not observed player behavior.

## Distinctions that generate design

- **Sufficiency vs aspiration:** a viable ordinary route and a desirable
  exceptional expression are different functions.
- **Mechanical legality vs meaningful access:** party invitations, skill
  recognition, time and resource availability can make formally accessible
  content practically exclusive.
- **Reward vs activity:** an item can produce a new choice or social
  relationship rather than a larger number; a reward that only incentivizes
  repetition may undermine the desired experience.
- **Mastery vs compulsory progression:** distinguish optional expression,
  demanded competence, ongoing resource cost and durable achievement.
- **Failure vs erased investment:** know what an attempt risks and which
  biography/capacity persists after a setback.

Work through an actual play situation: player intent, input, system
response, readable consequence, subsequent choice and return after success
or failure. Trace the effect over repeated play and with different actors,
not only a first encounter. Compare a simpler substitute using existing
mechanics before proposing a new progression authority.

Example: a rare item offers a powerful cooperative opening without more
damage. Repeat group selection may turn its unique enabling effect into an
admission credential. Give ordinary players a distinct meaningful response
to the same threat and compare encounter readability, choice, substitution
and long-term opportunity. Do not assert balance or player preference
without appropriate observation. A concrete encounter candidate can be
valuable before implementation; playtest evidence and owner adoption remain
separate.

## Optional experiences, interaction roles and persistent history

A compelling sequence on paper may not be a coherent interactive
practice. Read the actual interaction owner: who can act, what is
displayed, what state is recorded, what happens when access is
unavailable, and which later behavior actually depends on it.
Distinguish noticing a world event, choosing an outcome, performing
a role and acquiring a persistent milestone. Shared UI or similar
text does not make these interchangeable.

Example: a civic observation shows two route stewards with
different expertise; a separate companion moment expresses sharing
decision authority while remaining physically helpful. Write each
so it stands alone. A player who encounters both may discover a
complementary understanding of cooperation, regardless of order.
If the bond is gated by existing progression, preserve that
condition. Do not make the observation unlock the bond, assert
a shared history or require a verdict unless that is a separately
designed and authorized mechanic. Write actual title, summary and
detail to fit the existing affordance before inventing a dialogue
system. Compare the concise original, a new independent expression
and a larger mechanic as different candidates. Consider skipped,
repeated and unavailable interactions. Actual player response,
readability and runtime remain separate from source compatibility
and artistic intent.

## Protective activity as an enabling relationship

Defensive strength, successful damage mitigation, and enabling another actor's accomplishment are distinct. Model the actual recipient, threat, temporal window, spatial relation, competing duties, effect and downstream activity. A protector can reduce damage yet contribute nothing to a particular objective; an ally can complete an objective without needing protection. Design around a meaningful consequence, not a button press or an invulnerability requirement.

Worked example (source-based design, not playtest): Atlas Midgard's [player protection function](https://github.com/ThorStarlord/atlas-midgard/blob/6aa20c8ea0a5bade61e39f634573d78309898cfb/game/scripts/player_controller.gd#L250-L265) protects a nominated ally within 4.5 units during Intercept (0.60 incoming multiplier); Hold the Line protects allies within 3.5 units against a source in front during its active window (0.55). The [combatant receiver](https://github.com/ThorStarlord/atlas-midgard/blob/6aa20c8ea0a5bade61e39f634573d78309898cfb/game/scripts/runtime/combatant.gd#L47-L73) applies the multiplier before barrier absorption and [combines eligible protectors by minimum](https://github.com/ThorStarlord/atlas-midgard/blob/6aa20c8ea0a5bade61e39f634573d78309898cfb/game/scripts/runtime/combatant.gd#L231-L247), not multiplicative stacking. Historical source contracts, not current behavior guarantees.

Hold base damage at 40, recipient HP at 30, zero barrier, other multipliers at 1, no other protector. Eligible Intercept yields 24 damage, leaving 6 HP; outside its conditions the hit defeats the recipient. These are calculated cases, not engine runs. At 50 HP or without a threat, protection may no longer be necessary for immediate survival. Change the task to keeping a route worker alive long enough to finish a meaningful operation: protection becomes a possible enabler of accomplishment beyond survival. Verify the actual objective receiver, ally agency and timing before claiming realization.

Generate alternatives by varying the receiving activity, not just damage: protect a moving courier with a short nominated window; hold a chokepoint so several allies complete independent actions; choose whom to assist when objectives compete; or prevent the threat through reconnaissance or interruption. Preserve a viable ordinary route unless class-specific necessity is an intended constraint. Design readable threat/ally intentions, choices, consequences and recovery; assess actual play, balance and progression separately.

### Realize vulnerability at the intended configuration scope

Recipient vulnerability is a design condition, not necessarily a property
of an entire actor class. Distinguish shared script default, explicit
scene-template assignment, instance-specific configuration and subsequent
runtime assignment. In the inspected Atlas source the
[Combatant script](https://github.com/ThorStarlord/atlas-midgard/blob/6aa20c8ea0a5bade61e39f634573d78309898cfb/game/scripts/runtime/combatant.gd#L11-L13)
declares max_health 100; the [player](https://github.com/ThorStarlord/atlas-midgard/blob/6aa20c8ea0a5bade61e39f634573d78309898cfb/game/actors/player_proxy.tscn)
and [companion](https://github.com/ThorStarlord/atlas-midgard/blob/6aa20c8ea0a5bade61e39f634573d78309898cfb/game/actors/companion_proxy.tscn)
templates explicitly declare 100 and 90, whereas the
[enemy template](https://github.com/ThorStarlord/atlas-midgard/blob/6aa20c8ea0a5bade61e39f634573d78309898cfb/game/actors/enemy_proxy.tscn)
does not explicitly set it on the combatant. But the
[enemy controller](https://github.com/ThorStarlord/atlas-midgard/blob/6aa20c8ea0a5bade61e39f634573d78309898cfb/game/scripts/runtime/enemy_actor.gd#L40-L53)
assigns definition health and resets runtime. A shared default change
cannot be presumed to realize a recipient-specific protective experience.
A companion template change is still broader than an encounter-specific
actor. Use [prospective authored configuration](cli-operations-v1.md)
when comparing such candidate patches, then inspect the actual initializer
and objective receiver. Choose the scope that changes the intended
activity while preserving unrelated actors and ordinary routes. The
30-HP contrast is a source-design discriminator, not a playtested
balance prescription or a claim that the proposed rescue already exists.
