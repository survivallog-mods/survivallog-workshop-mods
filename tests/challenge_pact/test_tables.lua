local T = require("pact.tables")
local function seq(f, t, want, msg)
  local got = {}
  for i = 1, #t do got[i] = f(t[i]) end
  deep(got, want, msg)
end
local function flat(f, diff, dims, want, msg)
  local got = {}
  for tier = 1, 5 do
    local r = f(tier, diff)
    for d = 1, #dims do
      if r[dims[d]] then got[#got + 1] = r[dims[d]] end
    end
  end
  deep(got, want, msg)
end

seq(T.tier_of, {0, 1, 2, 3, 5, 6, 10, 11, 20, 21, 99}, {1, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5}, "守约档位")
seq(T.break_tier_of, {0, 1, 2, 3, 4, 5, 9}, {1, 1, 2, 3, 4, 5, 5}, "破戒档位")
seq(T.cap_gain, {1, 2, 3, 4, 5}, {0, 0, 1, 2, 3}, "上限成长")
seq(T.again_hit, {1, 2, 3, 4}, {2, 3, 5, 6}, "再犯")
seq(T.void_cap, {1, 2, 3, 4}, {-6, -10, -16, -20}, "毁约上限")
eq(T.milestone(1), nil); eq(T.milestone(2), "ration"); eq(T.milestone(3), nil)
eq(T.milestone(4), "tea"); eq(T.milestone(5), "medal")
eq(T.half_up(2.5), 3); eq(T.half_up(-2.5), -3); eq(T.half_up(1.5), 2); eq(T.half_up(1.4), 1)
eq(T.ward_key(3), "buff:pact_ward_3"); eq(T.backlash_key(5), "buff:pact_backlash_5")
eq(T.tonic_key(3, 2), "item:pact_tonic_t3_d2")

local pd = { "morale", "stamina", "satiety", "vitality" }
flat(T.potion, 1, pd, {3,3, 5,5, 5,5,5, 8,8,8,3, 8,8,8,5}, "补剂 轻度")
flat(T.potion, 2, pd, {5,5, 10,10, 10,10,10, 15,15,15,5, 15,15,15,10}, "补剂 中度")
flat(T.potion, 3, pd, {8,8, 15,15, 15,15,15, 23,23,23,8, 23,23,23,15}, "补剂 重度")
flat(T.potion, 4, pd, {10,10, 20,20, 20,20,20, 30,30,30,10, 30,30,30,20}, "补剂 极重")
eq(T.potion(1, 2).satiety, nil, "一档没有饱腹"); eq(T.potion(3, 2).vitality, nil, "三档没有生命")

local hd = { "morale", "stamina", "satiety" }
flat(T.attr_hit, 1, hd, {-5, -10,-5, -10,-10,-5, -15,-10,-10, -15,-15,-10}, "扣属性 轻度")
flat(T.attr_hit, 2, hd, {-10, -20,-10, -20,-20,-10, -30,-20,-20, -30,-30,-20}, "扣属性 中度")
flat(T.attr_hit, 3, hd, {-15, -30,-15, -30,-30,-15, -45,-30,-30, -45,-45,-30}, "扣属性 重度")
flat(T.attr_hit, 4, hd, {-20, -40,-20, -40,-40,-20, -50,-40,-40, -50,-50,-40}, "扣属性 极重，单次不低于 −50")

for diff = 1, 4 do
  seq(function(t) return T.cap_loss(t, diff) end, {1, 2, 3, 4, 5},
      ({ [1] = {1,1,1,1,2}, [2] = {1,1,2,2,3}, [3] = {2,2,3,3,5}, [4] = {2,2,4,4,6} })[diff], "上限扣减")
  local m = {}
  for t = 1, 5 do m[t] = T.materials(t, diff).common .. "," .. T.materials(t, diff).mid end
  deep(m, ({ [1] = {"0,0","1,0","1,1","2,1","2,2"}, [2] = {"0,0","2,0","2,1","3,2","4,3"},
            [3] = {"0,0","3,0","3,2","5,3","6,5"}, [4] = {"0,0","4,0","4,2","6,4","8,6"} })[diff], "材料")
end
