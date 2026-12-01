--!strict

local Tokens = require("@game/ReplicatedStorage/Shared/Tokens")

local Theme = {}

local cache: { [string]: Color3 } = {}

function Theme.color(token: string): Color3
	local hit = cache[token]
	if hit then
		return hit
	end
	local hex = Tokens.colors[token]
	assert(hex, `no colour token {token}`)
	local c = Color3.fromHex(hex)
	cache[token] = c
	return c
end

function Theme.font(kind: "display" | "body"): Font
	local f = Tokens.fonts[kind]
	return Font.fromName(f.family, (Enum.FontWeight :: any)[f.weight])
end

return Theme
