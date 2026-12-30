local terminal = "com.superlogical.terminal"
local login_shell = "/run/current-system/sw/bin/bash"

local function foreground_process(block_id)
	if not block_id then
		return nil
	end
	local process = rex.block.call(terminal, "process", { block_id = block_id })
	return process and (process.foreground or process.child)
end

rex.action({
	name = "select_session_by_position",
	title = "Go to Session by Position",
	category = "Session",
	args = { position = "integer" },
	run = function(ctx, args)
		local listing = rex.call("session.list")
		local session = listing and listing.sessions and listing.sessions[args.position]
		if session then
			rex.client.queue("session.select", { session_id = session.session_id })
		end
	end,
})

rex.action({
	name = "select_tab_by_position",
	title = "Go to Tab by Position",
	category = "Tab",
	args = { position = "integer" },
	run = function(ctx, args)
		local view = rex.session.view({})
		local window = view and view.windows and view.windows[args.position]
		if window then
			rex.client.queue("session.select", { session_id = ctx.session_id, window_id = window.window_id })
		end
	end,
})

rex.action({
	name = "open_command_pane",
	title = "Open Command Pane",
	category = "Pane",
	args = { command = "string" },
	run = function(ctx, args)
		local origin_process = foreground_process(ctx.block_id)
		local split = rex.session.new_split({
			anchor_id = ctx.block_id,
			direction = "horizontal",
			side = "after",
			focus = true,
			layout = rex.layout.block({
				flavor = terminal .. ".shell",
				options = {
					shell = login_shell,
					command = {
						login_shell,
						command_pane_shell_flag or "-c",
						"export REX_ORIGIN_BLOCK=" .. (ctx.block_id or "") .. "; " .. args.command,
					},
					cwd = origin_process and origin_process.cwd or nil,
				},
			}),
		})
		if split then
			rex.session.zoom_block({ block_id = split.block_ids[1], zoom = true })
		end
	end,
})

local function active_window_has_zoomed_pane()
	local view = rex.session.view({})
	for _, window in ipairs(view and view.windows or {}) do
		if window.window_id == view.active_window_id then
			return window.zoomed_block_id ~= nil
		end
	end
	return false
end

rex.action({
	name = "cycle_pane_focus_keeping_zoom",
	title = "Cycle Pane Focus Keeping Zoom",
	category = "Pane",
	args = { direction = "string" },
	repeats = true,
	run = function(ctx, args)
		local pane_was_zoomed = active_window_has_zoomed_pane()
		rex.session["focus_" .. args.direction .. "_pane"]({ wrap = true })
		if pane_was_zoomed then
			rex.session.zoom_block({ zoom = true })
		end
	end,
})

rex.action({
	name = "step_tab_unless_nvim",
	title = "Step Tab Unless Neovim Has Focus",
	category = "Tab",
	args = { key = "string", tab_action = "string" },
	run = function(ctx, args)
		local process = foreground_process(ctx.block_id)
		if process and process.name == "nvim" then
			rex.client.queue("pane.send_key", { key = args.key })
		else
			rex.client.queue(args.tab_action)
		end
	end,
})

rex.action({
	name = "route_page_key",
	title = "Page Through Inline Codex or Send Page Key",
	category = "Pane",
	args = { key = "string", scroll_action = "string" },
	repeats = true,
	run = function(ctx, args)
		local process = foreground_process(ctx.block_id)
		if process and process.name == "codex" then
			local modes = rex.block.call(terminal, "modes", { block_id = ctx.block_id })
			if modes and modes.screen == "primary" then
				rex.client.queue(args.scroll_action)
				return
			end
		end
		rex.client.queue("pane.send_key", { key = args.key })
	end,
})

rex.action({
	name = "write_key_sequence",
	title = "Write Key Sequence",
	category = "Pane",
	args = { sequence = "string" },
	run = function(ctx, args)
		if ctx.block_id then
			rex.block.call(terminal, "write", { block_id = ctx.block_id, data = args.sequence })
		end
	end,
})

require("agent_resume_action")
