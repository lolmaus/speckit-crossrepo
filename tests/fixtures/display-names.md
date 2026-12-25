# Profile names

Follow [the plan](plan.md) and [the two stories](spec.md). Each path starts with the member ID. Run each member's commands in that member's root.

## Phase 1. Setup

The workspace already contains the three checkouts. Before the first code edit, recheck all branches and working trees as specified in the plan.

## Phase 2. Prerequisites

Read the rules in the plan. Use CommonJS and leave every `check.cjs` unchanged. The coordinator handles package refreshes.

## Phase 3. User story 1 (P1)

Return the same trimmed name in the browser and the API.

- [ ] T001 [US1] Export `label(name)` in `lib/index.cjs`. Return `name.trim()` for the initial contract. Run `node check.cjs`.

After T001 passes, the coordinator runs `bash refresh.sh` in central. Verify both installed copies before T002 and T003.

- [ ] T002 [P] [US1] Export `present(name)` in `front/app.cjs`. Return the result of `label(name)` from `@demo/contract` unchanged. Run `node check.cjs`.
- [ ] T003 [P] [US1] Export `present(name)` in `back/app.cjs`. Return `{ label: label(name) }` with `label` from `@demo/contract`. Run `node check.cjs`.

Both consumers must return `Ana` for `' Ana '` and `Guest` for two spaces in their respective formats. Report any mismatch to the coordinator. Follow the producer correction and refresh steps in the plan before closing this story.

## Phase 4. User story 2 (P2)

Expose the character count in the library. Verify the count independently of either consumer.

- [ ] T004 [US2] Add the `count(name)` export to `lib/index.cjs`. Preserve `label`. Run `node -e "require('node:assert/strict').equal(require('./index.cjs').count('Ana'), 3)"` and `node check.cjs`.

## Phase 5. Final checks

Refresh both consumers after the last library change. Require all three member checks to pass. Report the browser check separately as described in the plan.

## Dependencies and parallel work

Finish T001 and the package refresh before starting T002 and T003 in parallel. T004 shares `lib/index.cjs` with T001. Run T004 after story 1. After the second refresh, rerun the two consumer checks in parallel.

## Delivery order

Validate story 1 as the minimum release. Add story 2 only after both consumers agree on the label.
