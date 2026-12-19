local S = require("pact.caps")
eq(#S.UP_DENOMS, 34); eq(#S.DOWN_DENOMS, 11)
eq(S.key_up(1), "buff:pact_cap_up_01"); eq(S.key_up(34), "buff:pact_cap_up_34")
eq(S.key_down(11), "buff:pact_cap_down_11")

local function total(denoms, set)
  local n = 0
  for i in pairs(set) do n = n + denoms[i] end
  return n
end
for _, n in ipairs({ 0, 1, 2, 3, 7, 14, 15, 16, 18, 19, 464 }) do
  eq(total(S.UP_DENOMS, S.decompose(S.UP_DENOMS, n)), n, "正向凑出 " .. n)
end
eq(total(S.DOWN_DENOMS, S.decompose(S.DOWN_DENOMS, 88)), 88, "负向凑出 88")
eq(total(S.DOWN_DENOMS, S.decompose(S.DOWN_DENOMS, 151)), 151, "负向凑出 151")

local function nops(a, b, c, d) return #S.plan(a, b, c, d) end
eq(nops(S.decompose(S.UP_DENOMS, 15), {}, S.decompose(S.UP_DENOMS, 16), {}), 1, "15 到 16 只加一个")
eq(nops(S.decompose(S.UP_DENOMS, 18), {}, S.decompose(S.UP_DENOMS, 19), {}), 3, "18 到 19 要三步")
eq(nops(S.decompose(S.UP_DENOMS, 14), {}, S.decompose(S.UP_DENOMS, 15), {}), 4, "14 到 15 要四步")
eq(#S.first(S.plan(S.decompose(S.UP_DENOMS, 14), {}, S.decompose(S.UP_DENOMS, 15), {}), 3), 3, "分步做")

deep(S.reward({ up = 0, down = 2 }, 3), { up = 1, down = 0 }, "先抵扣")
deep(S.reward({ up = 5, down = 0 }, 2), { up = 7, down = 0 })
deep(S.penalty({ up = 5, down = 0 }, 3, { satiety = 100, morale = 100, stamina = 100 }), { up = 2, down = 0 })
deep(S.penalty({ up = 0, down = 0 }, 60, { satiety = 100, morale = 100, stamina = 100 }), { up = 0, down = 50 }, "最低到 50")
deep(S.penalty({ up = 0, down = 0 }, 60, { satiety = 120, morale = 100, stamina = 90 }), { up = 0, down = 40 }, "按最低的一项")
deep(S.penalty({ up = 0, down = 0 }, 60, { satiety = 50, morale = 60, stamina = 70 }), { up = 0, down = 0 }, "已经到线")
deep(S.voided({ up = 30, down = 0 }, 10, { satiety = 100, morale = 100, stamina = 100 }), { up = 0, down = 10 })
deep(S.voided({ up = 0, down = 0 }, 10, { satiety = 55, morale = 60, stamina = 70 }), { up = 0, down = 5 })

reset()
buff.add(actor.player(), S.key_up(34))         -- 身上只有一个 15
local live = S.read_live()
eq(live.up[34], true, "读出身上挂着的")
eq(S.sync(3, { up = 16, down = 0 }), 1, "补上一个 1")
eq(buff.has(actor.player(), S.key_up(1)), true)
eq(#called("buff.add") + #called("buff.remove"), 2, "测试里加的那一次加同步补的那一次")
eq(S.sync(3, { up = 16, down = 0 }), 0, "已经对齐就什么都不做")
