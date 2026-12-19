local Q = require("pact.quickref")

reset()
stub.items = { [2110] = { kind = "food", sub = 2 }, [2502] = { kind = "food", sub = 1 },
               [2400] = { kind = "medicine", sub = 0 }, [20001] = { kind = "material", sub = 0 } }
stub.bag = { { item = 2110, count = 1 }, { item = 2502, count = 3 }, { item = 2400, count = 2 }, { item = 20001, count = 9 } }
local id = require("pact.contracts").HOME_STORAGE[1]
stub.handles[id] = { 77 }
stub.storage[77] = { { item = 2110, count = 2 }, { item = 2502, count = 1 } }
local r = Q.build("vegetarian")
deep(r.banned, { { item = 2110, count = 3 } }, "背包和家里合并")
deep(r.allowed, { { item = 2400, count = 2 }, { item = 2502, count = 4 } }, "药品也列，按编号升序")
eq(r.more_banned, 0); eq(r.more_allowed, 0)
eq(Q.build("nocraft"), nil, "没有速查表的契约返回空")

reset()
stub.items = { [2158] = { kind = "food", sub = 10 } }
stub.bag = { { item = 2158, count = 1 } }
eq(Q.build("boozer").done, false, "今天还没喝")
deep(Q.build("boozer").todo, { { item = 2158, count = 1 } })
require("pact.ledger").set_met(3, 9); stub.day = 3
eq(Q.build("boozer").done, true)

reset()
eq(#Q.build("vegetarian").banned, 0, "背包空、家里空")

reset()
stub.items, stub.bag = {}, {}
for i = 1, 35 do
  local ref = 30000 + i
  stub.items[ref] = { kind = "food", sub = 2 }
  stub.bag[#stub.bag + 1] = { item = ref, count = 1 }
end
r = Q.build("vegetarian")
eq(#r.banned, 30, "每栏最多 30 行"); eq(r.more_banned, 5)
