local visibility = hs.json.decode([[@menuBarVisibility@]])

local function applyVisibility(control)
	local label = control.AXTitleUIElement
	local key = control.AXIdentifier or (label and label.AXValue)
	local desired = visibility[key]
	if desired == nil then
		return
	end
	if control.AXRole == "AXCheckBox" then
		if control.AXValue == (desired and 0 or 1) then
			control:performAction("AXPress")
		end
	elseif type(desired) == "string" and control.AXValue ~= desired then
		control:performAction("AXPress")
		for _, menu in ipairs(control.AXChildren or {}) do
			for _, item in ipairs(menu.AXChildren or {}) do
				if item.AXTitle == desired then
					item:performAction("AXPress")
					return
				end
			end
		end
	end
end

local function settingsWindow()
	local settings = hs.application.get("com.apple.systempreferences")
	return settings and (hs.axuielement.applicationElement(settings).AXWindows or {})[1]
end

if settingsWindow() then
	return
end

hs.execute("/usr/bin/open -gj x-apple.systempreferences:com.apple.ControlCenter-Settings.extension")
local deadline = hs.timer.secondsSinceEpoch() + 5
local controls = hs.axuielement.searchCriteriaFunction({ "AXCheckBox", "AXPopUpButton" })
local searching = false
hs.timer.doUntil(function()
	return hs.timer.secondsSinceEpoch() >= deadline
end, function(timer)
	local window = settingsWindow()
	if searching or not window then
		return
	end
	searching = true
	window:elementSearch(function(message, results)
		searching = false
		local settings = hs.application.get("com.apple.systempreferences")
		if message ~= "completed" or not settings or not settings:isHidden() then
			timer:stop()
			return
		end
		local menuBarPane = false
		for _, control in ipairs(results) do
			if control.AXIdentifier == "controlcenter-spotlight-id" then
				menuBarPane = true
				break
			end
		end
		if not menuBarPane then
			return
		end
		timer:stop()
		for _, control in ipairs(results) do
			applyVisibility(control)
		end
		window.AXCloseButton:performAction("AXPress")
	end, controls, { depth = 12 })
end, 0.5)
