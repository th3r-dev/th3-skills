--!strict

local Settings = {}

export type Level = "Full" | "Reduced" | "Off"
export type Effects = Level | "Auto"
export type Settings = {
	music: number,
	sound: number,
	effects: Effects,
}

Settings.DEFAULTS = table.freeze({
	music = 60,
	sound = 80,
	effects = "Auto" :: Effects,
})

local EFFECTS = { Auto = true, Full = true, Reduced = true, Off = true }
local RANK = { Off = 0, Reduced = 1, Full = 2 }

local function volume(v: any, default: number): number
	if typeof(v) ~= "number" or v ~= v then
		return default
	end
	return math.clamp(math.floor(v + 0.5), 0, 100)
end

function Settings.validate(raw: any): Settings
	local t = if typeof(raw) == "table" then raw else {}
	local d = Settings.DEFAULTS
	return {
		music = volume(t.music, d.music),
		sound = volume(t.sound, d.sound),
		effects = if typeof(t.effects) == "string" and EFFECTS[t.effects]
			then t.effects
			else d.effects,
	}
end

function Settings.level(s: Settings, reducedMotion: boolean): Level
	if s.effects == "Auto" then
		return if reducedMotion then "Reduced" else "Full"
	end
	return s.effects :: Level
end

function Settings.allows(level: Level, need: Level): boolean
	return RANK[level] >= RANK[need]
end

return Settings
