local M = {}

function M.on_ui(e)
  if e.open then
    ui.fx(e.win, "coins", { level = "l" })
    ui.fx(e.win, "confetti", { level = "l" })
    ui.fx(e.win, "flash", { color = "gold" })
    sound.play("official:reward")
  end
end

return M
