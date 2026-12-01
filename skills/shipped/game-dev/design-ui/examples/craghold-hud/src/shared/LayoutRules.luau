--!strict

local LayoutRules = {}

LayoutRules.MIN_TEXT = 14
LayoutRules.MIN_ICON = 0.6

export type Node = {
	path: string,
	x: number,
	y: number,
	w: number,
	h: number,
	ancestors: { string },
	text: number?,
	textWidth: number?,
	iconOf: string?,
	hasChildren: boolean?,
	free: boolean?,
}

export type Finding = { rule: string, path: string, detail: string }

local function overlap(a: Node, b: Node): boolean
	local TOUCH = 1
	return a.x + a.w - TOUCH > b.x
		and b.x + b.w - TOUCH > a.x
		and a.y + a.h - TOUCH > b.y
		and b.y + b.h - TOUCH > a.y
end

local function related(a: Node, b: Node): boolean
	return table.find(a.ancestors, b.path) ~= nil or table.find(b.ancestors, a.path) ~= nil
end

function LayoutRules.check(nodes: { Node }): { Finding }
	local found: { Finding } = {}
	local byPath: { [string]: Node } = {}
	for _, n in nodes do
		byPath[n.path] = n
	end
	local function add(rule: string, path: string, detail: string)
		table.insert(found, { rule = rule, path = path, detail = detail })
	end

	for _, n in nodes do
		if n.hasChildren and (n.w < 1 or n.h < 1) then
			add("zero", n.path, `{n.w}x{n.h} with content inside`)
		end
		if n.text and n.text < LayoutRules.MIN_TEXT then
			add("small-text", n.path, `{n.text} px < {LayoutRules.MIN_TEXT}`)
		end
		if n.textWidth and n.textWidth > n.w + 1 then
			add("text-overflow", n.path, `text {n.textWidth} px in a {n.w} px box`)
		end
		local button = if n.iconOf then byPath[n.iconOf] else nil
		if button then
			local need = LayoutRules.MIN_ICON * math.min(button.w, button.h)
			if math.min(n.w, n.h) < need then
				add("small-icon", n.path, `{math.min(n.w, n.h)} px < {math.floor(need)} px`)
			end
		end
	end

	for i = 1, #nodes do
		local a = nodes[i]
		for j = i + 1, #nodes do
			local b = nodes[j]
			if not a.free and not b.free and not related(a, b) and overlap(a, b) then
				add("overlap", a.path, `overlaps {b.path}`)
			end
		end
	end
	return found
end

function LayoutRules.line(f: Finding): string
	return `LINT {f.rule} {f.path}: {f.detail}`
end

return LayoutRules
