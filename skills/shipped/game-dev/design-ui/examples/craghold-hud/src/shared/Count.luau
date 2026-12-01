--!strict

local Count = {}

function Count.steps(from: number, to: number, count: number): { number }
	local out = {}
	local span = to - from
	if span <= 0 then
		return { to }
	end
	local n = math.min(count, math.floor(span))
	for i = 1, n - 1 do
		local v = from + math.floor(span * i / n)
		if v > (out[#out] or from) then
			table.insert(out, v)
		end
	end
	table.insert(out, to)
	return out
end

return Count
