def on_ui_event(self, event: dict) -> None:
    kind = event.get("e")
    if kind == "tray" and self.tray is not None:
        self.tray.handle(event.get("id", ""))
    elif kind == "note.edit":
        self.notes.edit(event.get("id", ""), event.get("text", ""))
    elif kind == "note.delete":
        self.notes.delete(event.get("id", ""))
    elif kind == "app.add":
        self.schedule_tk(lambda: self.launcher.add_app(event.get("name", ""), event.get("path", ""), event.get("exe")))
    elif kind == "app.remove":
        self.schedule_tk(lambda: self.launcher.remove_app(event.get("name", "")))
    elif kind == "settings.open":
        self.settings.open_window(event.get("tab"))
    elif kind == "settings.save":
        def save_settings_now():
            self.settings.save(event.get("values", {}), event.get("api_key"), event.get("startup"), event.get("assistant_key"))
            self.tray.refresh()  # the startup switch also lives in the tray menu
        self.schedule_tk(save_settings_now)
    elif kind and kind.startswith("meeting."):
        self.schedule_tk(lambda: self.meetings_manager.handle(event))
