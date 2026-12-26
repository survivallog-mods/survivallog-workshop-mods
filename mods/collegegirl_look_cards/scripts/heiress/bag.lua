local B = {}

local Id = require("heiress.id")
local P = require("heiress.pack")

B.WIN = "heiress_bag"
B.TIERS = { 100, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000, 200000 }
B.DEFAULT_TIER = 4
B.CHUNK_MAX = 100000

local armed = false
local retry_scheduled = false

function B._reset()
  armed = false
  retry_scheduled = false
end

function B.format_cash(n)
  local s = tostring(math.floor(n))
  local out = s:reverse():gsub("(%d%d%d)", "%1,"):reverse()
  return out:gsub("^,", "")
end

function B.cash_amount()
  local idx = setting.get("opening_cash")
  return B.TIERS[idx] or B.TIERS[B.DEFAULT_TIER]
end

function B.can_claim()
  return Id.is_heiress() and tag.has("heiress") and not tag.has("heiress_bag_claimed")
end

local function give_money(amount)
  local left = money.give_left()
  if not left or left < amount then return 0 end
  local total, given = amount, 0
  while total > 0 do
    local chunk = math.min(total, B.CHUNK_MAX)
    if not money.give(chunk) then break end
    given = given + chunk
    total = total - chunk
  end
  return given
end

function B.on_container_open(e)
  if not B.can_claim() or (e and e.explore) then return end
  armed = true
  if not tag.has("heiress_bag_spotted") then
    tag.add("heiress_bag_spotted")
    talk.say("heiress_talk_bag_found")
  end
end

function B.try_open()
  if not armed or not B.can_claim() then
    armed = false
    retry_scheduled = false
    return false
  end
  local ok = ui.open(B.WIN, { cash = B.format_cash(B.cash_amount()) })
  if ok then
    armed = false
    retry_scheduled = false
    return true
  end
  if not retry_scheduled then
    retry_scheduled = true
    time.after(1, "heiress_bag_open")
  end
  return false
end

function B.on_action_done()
  if armed then B.try_open() end
end

function B.on_timer(e)
  if e and e.tag == "heiress_bag_open" then
    retry_scheduled = false
    B.try_open()
  end
end

function B.on_hour_start()
  if armed then B.try_open() end
end

function B.on_ui(e)
  if not e or e.win ~= B.WIN then return end
  if e.open then
    ui.set(B.WIN, "cash", B.format_cash(B.cash_amount()))
    return
  end
  if e.node == "later" then
    armed = false
    retry_scheduled = false
    ui.close(B.WIN)
    hint.show("heiress_hint_bag_later")
    return
  end
  if e.node ~= "claim" then return end
  if not B.can_claim() then
    ui.close(B.WIN)
    return
  end
  local amount = B.cash_amount()
  local given = give_money(amount)
  if given <= 0 then
    hint.show("heiress_hint_bag_blocked")
    return
  end
  P.give_bag()
  tag.add("heiress_bag_claimed")
  armed = false
  retry_scheduled = false
  sound.play("official:coin")
  hint.show("heiress_hint_bag_claimed", B.format_cash(given))
  ui.close(B.WIN)
end

return B
