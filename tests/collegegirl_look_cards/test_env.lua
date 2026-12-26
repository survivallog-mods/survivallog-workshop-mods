eq(player.protagonist(), "workingboy", "默认不是这张卡")
stub.protagonist = "card:evening_dress"
eq(player.protagonist(), "card:evening_dress", "可以切成这张卡")
reset(); eq(stub.protagonist, "workingboy", "reset 之后恢复默认")

event.on("hour_start", function()
  for _ = 1, 15 do inv.add(20004, 1) end
  for _ = 1, 5 do inv.add(20004, 2, { drop = true }) end
end)
eq(pcall(fire, "hour_start", {}), true, "15 次不带、5 次带 drop，正好到上限")

reset()
event.on("hour_start", function()
  for _ = 1, 16 do inv.add(20004, 1) end
  for _ = 1, 5 do inv.add(20004, 1, { drop = true }) end
end)
local ok, err = pcall(fire, "hour_start", {})
eq(ok, false, "21 次报错"); eq(tostring(err):find("inv limit 20", 1, true) ~= nil, true, "报的是总次数")

reset()
event.on("hour_start", function() inv.add(20004, 21, { drop = true }) end)
ok, err = pcall(fire, "hour_start", {})
eq(tostring(err):find("inv drop max 20", 1, true) ~= nil, true, "带 drop 一次最多 20 件")

reset()
event.on("hour_start", function() for _ = 1, 6 do inv.add(20004, 1, { drop = true }) end end)
ok, err = pcall(fire, "hour_start", {})
eq(tostring(err):find("inv drop limit 5", 1, true) ~= nil, true, "带 drop 的最多 5 次")

reset()
event.on("hour_start", function() for _ = 1, 9 do tag.add("t") end end)
ok, err = pcall(fire, "hour_start", {})
eq(tostring(err):find("tag limit 8", 1, true) ~= nil, true, "tag 一次最多 8 次")

reset()
event.on("hour_start", function() for _ = 1, 9 do counter.add("c", 1) end end)
ok, err = pcall(fire, "hour_start", {})
eq(tostring(err):find("counter limit 8", 1, true) ~= nil, true, "counter 一次最多 8 次")

eq(pcall(contact.meet, "contact:nope"), false, "没声明的联系人报错")
eq(pcall(sms.send, "sms:nope"), false, "没声明的短信报错")

reset()
stub.met.before, stub.sms.before = true, true
reset()
tag.add("sample")
eq(called("tag.add")[1][1], "sample", "tag.add 记进调用记录")
eq(next(stub.met), nil, "reset 之后 stub.met 是空的"); eq(next(stub.sms), nil, "reset 之后 stub.sms 是空的")
