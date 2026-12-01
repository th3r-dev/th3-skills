--!strict

local Pickup = {}
Pickup.__index = Pickup

export type Definition = {
	kind: string,
	value: number,
	respawnSeconds: number,
}

export type Pickup = typeof(setmetatable(
	{} :: {
		definition: Definition,
		_availableAt: number,
	},
	Pickup
))

function Pickup.new(definition: Definition): Pickup
	local self = {
		definition = definition,
		_availableAt = 0,
	}
	return setmetatable(self, Pickup)
end

function Pickup.isAvailable(self: Pickup, now: number): boolean
	return now >= self._availableAt
end

function Pickup.take(self: Pickup, now: number): number
	if not self:isAvailable(now) then
		return 0
	end
	self._availableAt = now + self.definition.respawnSeconds
	return self.definition.value
end

return Pickup
