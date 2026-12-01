--!strict

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local RunService = game:GetService("RunService")

local Hud = require("@self/Hud")
local KeyShop = require("@self/KeyShop")
local LayoutLint = require("@self/LayoutLint")
local SettingsPanel = require("@self/SettingsPanel")

local player = Players.LocalPlayer
local shop = KeyShop.new(player)
local settings = SettingsPanel.new(player)
Hud.new(player, function()
	shop:open()
end, function()
	settings:toggle()
end)

ProximityPromptService.PromptTriggered:Connect(function(prompt)
	if prompt.Name == "OpenShop" then
		shop:open()
	end
end)

if RunService:IsStudio() then
	task.delay(5, LayoutLint.run)
end
