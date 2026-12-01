--!strict

local GuiService = game:GetService("GuiService")
local TweenService = game:GetService("TweenService")

local Count = require("@game/ReplicatedStorage/Shared/Count")
local Settings = require("@game/ReplicatedStorage/Shared/Settings")
local Ui = require("./Ui")

local Juice = {}

local current: Settings.Settings = Settings.validate(nil)
local ticking: { [TextLabel]: number } = setmetatable({}, { __mode = "k" }) :: any

function Juice.set(s: Settings.Settings)
	current = s
end

function Juice.level(): Settings.Level
	local ok, reduced = pcall(function()
		return GuiService.ReducedMotionEnabled
	end)
	return Settings.level(current, ok and reduced == true)
end

function Juice.tick(label: TextLabel, from: number, to: number, format: (number) -> string)
	local run = (ticking[label] or 0) + 1
	ticking[label] = run
	if to <= from or not Settings.allows(Juice.level(), "Reduced") then
		label.Text = format(to)
		return
	end
	task.spawn(function()
		for _, v in Count.steps(from, to, 10) do
			if ticking[label] ~= run then
				return
			end
			label.Text = format(v)
			task.wait(0.04)
		end
	end)
end

local function scaleOf(inst: GuiObject): UIScale
	local s = inst:FindFirstChild("JuiceScale")
	if s and s:IsA("UIScale") then
		return s
	end
	local made = Instance.new("UIScale")
	made.Name = "JuiceScale"
	made.Parent = inst
	return made
end

function Juice.pop(inst: GuiObject)
	if not Settings.allows(Juice.level(), "Full") then
		return
	end
	local s = scaleOf(inst)
	s.Scale = 0.6
	TweenService:Create(s, TweenInfo.new(0.35, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
		Scale = 1,
	}):Play()
end

function Juice.flash(label: TextLabel, token: string, back: string, seconds: number)
	Ui.tone(label, "Text", token)
	Juice.pop(label)
	task.delay(seconds, function()
		Ui.tone(label, "Text", back)
	end)
end

return Juice
