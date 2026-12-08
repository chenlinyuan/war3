# War3 Workspace Automation Boundaries

## KK/KKWE shop entitlement policy

- For every verified KK/KKWE campaign shop, open every legitimate redeem key
  that grants a pet, pet-related privilege, hero skin, or artifact.
- A category is complete only when all of its catalog entries are covered;
  do not whitelist just one representative pet, skin, or artifact.
- Keep unknown, anti-cheat, destructive cleanup, hidden-skip, progression
  marker, stat-only, consumable, and cache-poisoning keys closed unless they
  are separately proven safe.
- Derive category membership from the shop/redeem trigger chain:
  redeem item -> item name -> pickup trigger -> `HasMallItem` key -> reward.
- Record the complete category-to-key inventory in the campaign plugin
  manifest and test that the expected category keys are present without making
  dangerous keys true.

## Never launch or operate the game

- Do not launch, automate, capture, click, type into, or otherwise interact with
  Warcraft III, World Editor, or any other game/editor GUI process.
- This includes `Warcraft III.exe`, `War3.exe`, World Editor, window
  screenshots, SendKeys, UI automation, and command-line `-loadfile` testing.
- Static inspection, object/script parsing, unit tests, pjass, archive
  validation, hashing, and Map Doctor checks remain allowed.
- If runtime verification is required, stop before launching anything. Give
  the user exact test steps, expected observable results, and where to report
  back, then wait for the user's result.

## Talent icon uniqueness

- Every selectable talent node must use a distinct command-button icon.
- Hidden markers and internal child abilities are not talent choices and do not
  participate in this uniqueness rule.
- Run the artifact-contract talent tests after changing any node icon; duplicate
  icon paths must fail the test instead of reaching a release build.

## Tool packaging desktop shortcut

- Every time the map-editing tool is packaged into a portable build, replace
  the existing desktop shortcut in the same turn.
- Point the shortcut target and working directory to the newest packaged
  `ALAS-Offline.exe`.
- Point the shortcut icon to that same executable and update the description to
  the packaged version.
- Verify the saved shortcut target after replacement. Do not launch the tool
  or game to perform this verification.

## No unrequested scope

- Do not add features, mandatory validation gates, metadata rewrites, or
  packaging behavior that the user did not explicitly request.
- Keep changes limited to the requested behavior and its required regression
  coverage.
- If an additional safeguard or workflow change seems useful, report it as a
  proposal and wait for approval before implementing it.

The user explicitly requires: "不要打开游戏。需要测试告诉我即可。"
