local prefix = "ctrl+b"

local function bind_prefixed(keys, action, args)
	if type(keys) == "string" then
		keys = { keys }
	end
	for _, key in ipairs(keys) do
		rex.bind(prefix .. ">" .. key, action, args)
	end
end

local function bind_tab_step(key, tab_action)
	rex.bind(key, "step_tab_unless_nvim", { key = key, tab_action = tab_action })
end

local function bind_codex_scrollback(key, scroll_action)
	rex.bind(key, function(context)
		if not context.block_id then
			return false
		end
		local process = rex.block.call("com.superlogical.terminal", "process", {})
		if not (process and process.foreground and process.foreground.name == "codex") then
			return false
		end
		local modes = rex.block.call("com.superlogical.terminal", "modes", {})
		if not modes or modes.screen ~= "primary" then
			return false
		end
		rex.client.queue(scroll_action)
		return true
	end)
end

bind_prefixed("a", "client.config.reload")
bind_prefixed("d", "client.visibility.toggle")
bind_prefixed("w", "client.settings")

bind_prefixed("c", "client.tab.new")
bind_prefixed("r", "client.tab.rename")
rex.bind("ctrl+shift+w", "client.tab.close")
rex.bind("cmd+w", "client.window.close")
rex.bind("shift+cmd+r", "client.config.reload")
rex.bind("cmd+k", "com.superlogical.terminal.clear")
bind_prefixed("shift+7", "client.tab.close")
bind_prefixed("pageup", "client.tab.previous")
bind_prefixed("pagedown", "client.tab.next")
bind_codex_scrollback("pageup", "client.scroll.page_up")
bind_codex_scrollback("pagedown", "client.scroll.page_down")
bind_tab_step("ctrl+pageup", "client.tab.previous")
bind_tab_step("ctrl+pagedown", "client.tab.next")
rex.bind("ctrl+shift+pageup", "client.tab.move.backward")
rex.bind("ctrl+shift+pagedown", "client.tab.move.forward")
local shifted_digits_with_tmux_meaning = { [5] = true, [7] = true }
for position = 1, 9 do
	bind_prefixed(tostring(position), "select_tab_by_position", { position = position })
	if not shifted_digits_with_tmux_meaning[position] then
		bind_prefixed("shift+" .. position, "select_session_by_position", { position = position })
	end
end

bind_prefixed("shift+n", "session.new")
bind_prefixed("shift+w", "session.rename")
bind_prefixed("shift+d", "session.close")
bind_prefixed("g", "session.switch")
bind_prefixed({ "s", "ctrl+s" }, "session.switch")

bind_prefixed("x", "client.close")
bind_prefixed("z", "pane.zoom")
bind_prefixed("left", "pane.focus.left")
bind_prefixed("down", "pane.focus.down")
bind_prefixed("up", "pane.focus.up")
bind_prefixed("right", "pane.focus.right")
bind_prefixed({ "o", "ctrl+o" }, "cycle_pane_focus_keeping_zoom", { direction = "next" })
bind_prefixed("shift+o", "cycle_pane_focus_keeping_zoom", { direction = "previous" })
bind_prefixed("shift+5", "pane.split.right")
bind_prefixed("shift+'", "pane.split.down")
bind_prefixed("[", "pane.copy_mode.enter")
bind_prefixed("ctrl+c", "pane.move_to_new_tab")
bind_prefixed("shift+b", "client.sidebar.toggle")
bind_prefixed("shift+/", "client.palette.toggle")
bind_prefixed("shift+p", "pane.rename")
bind_prefixed({ "y", "ctrl+y" }, "insert_agent_resume_command")
bind_prefixed("shift+s", "session.new")
bind_prefixed("shift+left", "client.tab.move.backward")
bind_prefixed("shift+right", "client.tab.move.forward")
for key, direction in pairs({ h = "left", j = "down", k = "up", l = "right" }) do
	bind_prefixed("shift+" .. key, "pane.move", { direction = direction })
end

rex.mode("resize", { exclusive = true })
bind_prefixed("shift+r", "client.mode.enter", { name = "resize" })
for key, direction in pairs({
	left = "left",
	down = "down",
	up = "up",
	right = "right",
	h = "left",
	j = "down",
	k = "up",
	l = "right",
}) do
	rex.bind("resize/" .. key, "pane.resize", { direction = direction })
end
rex.bind("resize/=", "pane.balance")
rex.bind("resize/enter", "client.mode.exit")

for key, command in pairs({
	i = "lazygit",
	["shift+i"] = "review-changes",
	b = "btop",
	e = "code . -n",
	v = "nvim .",
	t = "claude-show-session | LESS='-R +G' less",
}) do
	bind_prefixed(key, "open_command_pane", { command = command })
end

rex.bind("ctrl+g", "pane.send_key", { key = "ctrl+b" })
rex.bind("ctrl+shift+c", "pane.copy")
rex.bind("ctrl+shift+v", "pane.paste")

for key, sequence in pairs({
	["shift+enter"] = "\27[13;2u",
	["ctrl+enter"] = "\27[13;5u",
	["alt+enter"] = "\27[13;3u",
	["ctrl+shift+up"] = "\27[1;6A",
	["ctrl+shift+down"] = "\27[1;6B",
}) do
	rex.bind(key, "write_key_sequence", { sequence = sequence })
end
