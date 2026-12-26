local D = {}

D.on = false

function D.log(name, ...)
  if not D.on then return end
  print("[heiress] " .. name, ...)
end

return D
