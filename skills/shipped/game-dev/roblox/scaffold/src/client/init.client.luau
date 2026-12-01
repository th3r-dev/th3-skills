--!strict

local Players = game:GetService("Players")

local player = Players.LocalPlayer
local coins = player:WaitForChild("leaderstats"):WaitForChild("Coins")

local gui = Instance.new("ScreenGui")
gui.Name = "Hud"
gui.ResetOnSpawn = false
gui.ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets
local label = Instance.new("TextLabel")
label.AnchorPoint = Vector2.new(0.5, 0)
label.Size = UDim2.fromScale(0.2, 0.07)
label.Position = UDim2.fromScale(0.5, 0.02)
label.BackgroundTransparency = 0.3
label.TextScaled = true
local fit = Instance.new("UITextSizeConstraint")
fit.MinTextSize = 14
fit.MaxTextSize = 32
fit.Parent = label
label.Parent = gui
gui.Parent = player:WaitForChild("PlayerGui")

local function show()
	label.Text = `Coins: {coins.Value}`
end
coins.Changed:Connect(show)
show()
