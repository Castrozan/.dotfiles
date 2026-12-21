local applications = {
    FortiTray = "com.fortinet.forticlient.macos.vpn",
    Hex = "anomaly.hex",
    ["Karabiner-Console-User-Server"] = "org.pqrs.Karabiner-Console-User-Server",
    Maccy = "org.p0deje.Maccy",
}

local function hasMenuItem(bundle)
    local application = hs.application.get(bundle)
    local bar = application and hs.axuielement.applicationElement(application).AXExtrasMenuBar
    for _, item in ipairs(bar and bar.AXChildren or {}) do
        local frame = item.AXFrame
        if frame and frame.y <= 0 and frame.w > 0 then
            return true
        end
    end
    return false
end

local function needsUpdate()
    for _, bundle in pairs(applications) do
        if hasMenuItem(bundle) then
            return true
        end
    end
    return hasMenuItem("com.apple.Spotlight")
end

local function settingsWindow()
    local settings = hs.application.get("com.apple.systempreferences")
    return settings and (hs.axuielement.applicationElement(settings).AXWindows or {})[1]
end

if not needsUpdate() or settingsWindow() then
    return
end

local function hideMenuItems(window, switches)
    for _, switch in ipairs(switches) do
        local label = switch.AXTitleUIElement
        local target = label and applications[label.AXValue]
        if (target or switch.AXIdentifier == "controlcenter-spotlight-id") and switch.AXValue == 1 then
            switch:performAction("AXPress")
        end
    end
    window.AXCloseButton:performAction("AXPress")
end

hs.execute("/usr/bin/open -g x-apple.systempreferences:com.apple.ControlCenter-Settings.extension")
local deadline = hs.timer.secondsSinceEpoch() + 5
hs.timer.doUntil(function()
    return hs.timer.secondsSinceEpoch() >= deadline
end, function(timer)
    local window = settingsWindow()
    if not window or window.AXTitle ~= "Menu Bar" then
        return
    end
    timer:stop()
    window:elementSearch(function(message, switches)
        if message == "completed" and window.AXTitle == "Menu Bar" then
            hideMenuItems(window, switches)
        end
    end, hs.axuielement.searchCriteriaFunction("AXCheckBox"), { depth = 12 })
end, 0.5)
