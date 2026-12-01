--!strict

local Tokens = {}

Tokens.colors = {
	Panel = "#14213D",
	OnPanel = "#FFF6E2",
	Muted = "#A9B4CC",
	Accent = "#FFB23F",
	OnAccent = "#14213D",
	PriceShort = "#FF6B5E",
	Danger = "#C8302A",
	OnDanger = "#FFFFFF",
	Level = "#5BD15B",
	Disabled = "#3A4560",
	OnDisabled = "#C5CBD8",
	Outline = "#0B1220",
	Backdrop = "#000000",
}

Tokens.textPairs = {
	{ "OnPanel", "Panel" },
	{ "Muted", "Panel" },
	{ "Accent", "Panel" },
	{ "PriceShort", "Panel" },
	{ "Level", "Panel" },
	{ "OnAccent", "Accent" },
	{ "OnDanger", "Danger" },
	{ "OnDisabled", "Disabled" },
}

Tokens.fonts = {
	display = { family = "Montserrat", weight = "Heavy" },
	body = { family = "BuilderSans", weight = "Medium" },
}

Tokens.radius = { plate = 12, button = 10 }
Tokens.outline = 3
Tokens.minTap = 44

return Tokens
