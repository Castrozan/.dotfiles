local focused_session_window_opener = require("focused_session_window_opener")

rex.action({
	name = "new_window_on_focused_session",
	title = "New Window on Current Session",
	category = "Window",
	run = function(ctx)
		rex.exec.start({ focused_session_window_opener, ctx.session_id }, { detach = true })
	end,
})

rex.bind("cmd+n", "new_window_on_focused_session")
