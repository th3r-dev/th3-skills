--!strict

local Wallet = {}
Wallet.__index = Wallet

export type Wallet = typeof(setmetatable(
	{} :: {
		coins: number,
		goal: number,
	},
	Wallet
))

function Wallet.new(goal: number): Wallet
	assert(goal > 0, "goal must be above 0")
	local self = {
		coins = 0,
		goal = goal,
	}
	return setmetatable(self, Wallet)
end

function Wallet.add(self: Wallet, amount: number): number
	assert(amount > 0, "amount must be above 0")
	self.coins = math.min(self.coins + amount, self.goal)
	return self.coins
end

function Wallet.hasWon(self: Wallet): boolean
	return self.coins >= self.goal
end

return Wallet
