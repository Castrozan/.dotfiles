local agent_resume_command_finder = "@agentResumeCommandFinder@"
local herdr_pane_command_line_over_rex = "@herdrPaneCommandLineOverRex@"

rex.action({
	name = "insert_agent_resume_command",
	title = "Insert Agent Resume Command",
	category = "Pane",
	run = function(ctx)
		if not ctx.block_id then
			return
		end
		local result = assert(rex.exec({ agent_resume_command_finder }, {
			env = {
				HERDR_PLUGIN_ACTION_ID = "insert-resume",
				HERDR_PANE_ID = ctx.block_id,
				HERDR_BIN_PATH = herdr_pane_command_line_over_rex,
				REX_AGENT_RESUME_SERVER = ctx.server or false,
			},
			timeout = 20,
		}))
		if not result.ok then
			error(result.stderr, 0)
		end
	end,
})
