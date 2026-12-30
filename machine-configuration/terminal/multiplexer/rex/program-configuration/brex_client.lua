local terminal = "com.superlogical.terminal"
local login_shell = "/run/current-system/sw/bin/bash"
local prefix = "ctrl+b"

local function must(result, why, detail)
	if result == nil then
		error(detail or why or "Rex did not answer", 0)
	end
	return result
end

local function current_view(ctx)
	return must(rex.call("session.view", { session_id = ctx.session_id }))
end

local function active_window_position(view)
	for position, window in ipairs(view.windows or {}) do
		if window.window_id == view.active_window_id then
			return position, window
		end
	end
end

local function ask_for_label(title, current)
	local label, why, detail = rex.ui.input({ title = title, value = current })
	if label == nil and why ~= "cancelled" then
		error(detail or why, 0)
	end
	return label
end

rex.action({
	name = "rename_tab",
	title = "Rename Tab",
	category = "Tab",
	run = function(ctx)
		local _, window = active_window_position(current_view(ctx))
		local label = window and ask_for_label("Tab name", window.label)
		if label then
			must(rex.call("session.set_window_label", {
				session_id = ctx.session_id,
				window_id = window.window_id,
				label = label,
			}))
		end
	end,
})

rex.action({
	name = "rename_session",
	title = "Rename Session",
	category = "Session",
	run = function(ctx)
		local label = ask_for_label("Session name", current_view(ctx).label)
		if label then
			must(rex.call("session.set_label", { session_id = ctx.session_id, label = label }))
		end
	end,
})

rex.action({
	name = "rename_pane",
	title = "Rename Pane",
	category = "Pane",
	run = function(ctx)
		local label = ctx.block_id and ask_for_label("Pane name")
		if label then
			must(rex.call("session.set_block_label", {
				session_id = ctx.session_id,
				block_id = ctx.block_id,
				label = label,
			}))
		end
	end,
})

rex.action({
	name = "move_tab",
	title = "Move Tab",
	category = "Tab",
	args = { step = "integer" },
	run = function(ctx, args)
		local view = current_view(ctx)
		local position, window = active_window_position(view)
		local target = position and position + args.step
		if not target or target < 1 or target > #view.windows then
			return
		end
		local before = view.windows[args.step > 0 and target + 1 or target]
		must(rex.call("session.move_window", {
			session_id = ctx.session_id,
			window_id = window.window_id,
			before_window_id = before and before.window_id,
		}))
	end,
})

local sides = {
	left = { direction = "horizontal", side = "before" },
	right = { direction = "horizontal", side = "after" },
	up = { direction = "vertical", side = "before" },
	down = { direction = "vertical", side = "after" },
}

rex.action({
	name = "move_pane",
	title = "Move Pane",
	category = "Pane",
	args = { direction = "string" },
	run = function(ctx, args)
		must(rex.call("session.focus_direction", {
			session_id = ctx.session_id,
			direction = args.direction,
		}))
		local _, window = active_window_position(current_view(ctx))
		local neighbour = window and window.focused_block_id
		if not neighbour or neighbour == ctx.block_id then
			return
		end
		must(rex.call("session.move_block", {
			session_id = ctx.session_id,
			block_id = ctx.block_id,
			anchor_block_id = neighbour,
			direction = sides[args.direction].direction,
			side = sides[args.direction].side,
		}))
		must(rex.call("session.focus_block", { session_id = ctx.session_id, block_id = ctx.block_id }))
	end,
})

rex.action({
	name = "move_pane_to_new_tab",
	title = "Move Pane to New Tab",
	category = "Pane",
	run = function(ctx)
		local window = must(rex.call("session.new_window", {
			session_id = ctx.session_id,
			focus = true,
			layout = rex.layout.block({
				flavor = terminal .. ".shell",
				options = { shell = login_shell, command = { login_shell, "-c", "exec cat" } },
			}),
		}))
		local placeholder = window.block_ids[1]
		must(rex.call("session.move_block", {
			session_id = ctx.session_id,
			block_id = ctx.block_id,
			anchor_block_id = placeholder,
		}))
		must(rex.call("block.close", { session_id = ctx.session_id, block_id = placeholder }))
		must(rex.call("session.focus_block", { session_id = ctx.session_id, block_id = ctx.block_id }))
	end,
})

rex.action({
	name = "new_session",
	title = "New Session",
	category = "Session",
	run = function()
		local created = must(rex.call("session.create", {
			initial_windows = {
				{ layout = rex.layout.block({ flavor = terminal .. ".shell" }) },
			},
		}))
		rex.client.queue("session.select", { session_id = created.session_id })
	end,
})

rex.action({
	name = "close_session",
	title = "Close Session",
	category = "Session",
	run = function(ctx)
		local listing = must(rex.call("session.list"))
		local remaining
		for _, session in ipairs(listing.sessions) do
			if session.session_id ~= ctx.session_id then
				remaining = remaining or session.session_id
			end
		end
		local answer = rex.ui.pick({
			title = "Close session " .. (current_view(ctx).label or "") .. " and everything in it?",
			items = { { id = "keep", title = "Keep it" }, { id = "close", title = "Close it" } },
		})
		if answer ~= "close" then
			return
		end
		if remaining then
			rex.client.perform({ action = "session.select", args = { session_id = remaining } })
		end
		must(rex.call("session.destroy", { session_id = ctx.session_id }))
	end,
})

local function bind_prefixed(key, action, args)
	rex.bind(prefix .. ">" .. key, action, args)
end

bind_prefixed("r", "rename_tab")
bind_prefixed("shift+w", "rename_session")
bind_prefixed("shift+p", "rename_pane")
bind_prefixed("shift+left", "move_tab", { step = -1 })
bind_prefixed("shift+right", "move_tab", { step = 1 })
rex.bind("ctrl+shift+pageup", "move_tab", { step = -1 })
rex.bind("ctrl+shift+pagedown", "move_tab", { step = 1 })
bind_prefixed("ctrl+c", "move_pane_to_new_tab")
bind_prefixed("shift+n", "new_session")
bind_prefixed("shift+s", "new_session")
bind_prefixed("shift+d", "close_session")
bind_prefixed("x", "pane.close")
bind_prefixed("w", "client.settings.open")
bind_prefixed("shift+/", "client.settings.open")
for _, key in ipairs({ "g", "s", "ctrl+s", "shift+b" }) do
	bind_prefixed(key, "client.session.pick")
end
bind_prefixed("[", "open_command_pane", {
	command = 'rex capture -b "$REX_ANCHOR_BLOCK" | nvim -R -c "normal G" -',
})
for key, direction in pairs({ h = "left", j = "down", k = "up", l = "right" }) do
	bind_prefixed("shift+" .. key, "move_pane", { direction = direction })
	bind_prefixed("shift+r>" .. key, "pane.resize", { direction = direction })
end
for _, direction in ipairs({ "left", "right", "up", "down" }) do
	bind_prefixed("shift+r>" .. direction, "pane.resize", { direction = direction })
end
rex.unbind("ctrl+shift+c", "pane.copy")
rex.unbind("ctrl+shift+v", "pane.paste")
