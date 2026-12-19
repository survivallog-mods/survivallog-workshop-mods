local L = require("pact.ledger")

reset()
for d = 1, 3 do L.mark(d, "keep", 0) end
deep(L.streaks(), { keep = 3, brk = 0 }, "连续守约 3 天")
L.mark(4, "break", 13)
deep(L.streaks(), { keep = 0, brk = 1 }, "破戒清零守约")
L.mark(5, "keep", 0); L.mark(6, "pass", 0); L.mark(7, "keep", 0)
deep(L.streaks(), { keep = 2, brk = 0 }, "顺延不打断")
eq(L.last_judged(), 7)

reset()
eq(L.mark_break(10, 13), true, "第一次"); eq(L.mark_break(10, 20), false, "同一天再犯")
L.mark_break(11, 9)
deep(L.streaks(), { keep = 0, brk = 2 }, "连续破戒 2 天")

reset()
L.mark_break(10, 13, 20); L.set_met(11, 8, 0)
eq(L.truncate(10, 0, 0), 2, "回到第 10 天 0 点：当天的破戒和之后的完成标记都作废")
eq(L.get(10), nil); eq(L.met(11), nil)
reset(); L.mark_break(10, 13, 20)
eq(L.truncate(10, 15, 0), 0, "平常读档不洗掉今天的破戒"); eq(L.get(10).v, "break")
reset(); L.mark_break(10, 13, 20)
eq(L.truncate(10, 13, 20), 0, "和存档同一分钟记的，算数")
reset(); L.mark_break(10, 13, 20)
eq(L.truncate(10, 13, 10), 1, "存档是 13:10 的：13:20 记的那次作废"); eq(L.get(10), nil)

reset()
L.mark_break(10, 0, 30); L.mark_midnight(11, 0, 2)
eq(L.truncate(10, 0, 0), 1, "落在 0 点：0 点半当场破的作废")
eq(L.get(10), nil); eq(L.midnight_done(11), nil, "之后那天的检查标记也清掉")
reset()
L.mark_break(10, 0, 2); L.mark_midnight(10, 0, 2)
eq(L.truncate(10, 0, 5), 0, "进出探索地图落在 0:05：之前记的都还在")
eq(L.get(10).h, 0); eq(L.midnight_done(10), true)
reset()
L.mark_break(10, 0, 30); L.mark_midnight(10, 0, 2)
eq(L.truncate(10, 0, 0), 1, "翻回当天 0 点：当场破的和检查标记都作废，新时间线里重查")
eq(L.get(10), nil); eq(L.midnight_done(10), nil)
reset()
L.mark(9, "keep", 0, 0); L.set_met(10, 0, 15)
eq(L.truncate(10, 0, 5), 1, "落点之前的都在，之后的作废")
eq(L.get(9).v, "keep"); eq(L.met(10), nil)

reset()
for h = 0, 23 do L.wave_sample(12, true, 0) end
eq(L.all_day_wave(12), true, "整天都在打尸潮")
reset()
for h = 0, 22 do L.wave_sample(12, true, 0) end
eq(L.all_day_wave(12), false, "差一个小时不算整天")
reset()
for h = 0, 23 do L.wave_sample(12, true, 0) end
L.wave_sample(12, true, 1)
eq(L.all_day_wave(12), false, "整点被合并过就不算")

reset()
for d = 1, 200 do L.mark(d, "keep", 0) end
eq(L.streaks().keep, 200, "长档的连续天数")

reset()
for d = 1, 400 do L.mark_break(d, 13, true) end
L.wave_sample(400, true, 0); L.set_met(400, 9); L.mark_midnight(400)
eq(L.streaks().brk, 201, "账本只留最近 201 天，连续天数最多数到这里")
eq(stored_bytes("pact_ledger") < 10000, true, "账本离官方单值 16 KB 的上限还远")

reset()
L.mark(9, "keep", 0); L.set_marker(9)
eq(L.marker(), 9)

reset()
store.set("pact_ledger", { days = { d0 = { v = "keep", h = 0, m = 0, done = true } }, met = {}, wave = { d0 = { f = 0, n = 1, skip = false } }, midnight = {} })
eq(L.get(0).v, "keep", "第 0 天字符串键正常读写")
L.wave_sample(0, false, 0)
L.wave_sample(1, false, 0)
L.wave_sample(2, false, 0)
L.mark(2, "keep", 0)
eq(L.get(0).v, "keep", "清理后旧记录保留")
eq(L.get(2).v, "keep", "稀疏天数清理后 store.set 不报错")

reset()
db.store.pact_ledger = { days = { [1] = { v = "keep", h = 0, m = 0, done = true } }, met = {}, wave = { [1] = { f = 0, n = 2, skip = false } }, midnight = { [1] = { h = 0, m = 0 } } }
eq(L.get(1).v, "keep", "兼容旧存档整数键")
eq(L.midnight_done(1), true, "兼容旧存档午夜标记")
L.mark(2, "keep", 0)
eq(L.get(1).v, "keep", "旧存档迁移保存后仍可读")
eq(L.get(2).v, "keep")
