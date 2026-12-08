"""Bulletins and solutions for individual Fujinon models.

Every entry is paraphrased from a Fujifilm document that is named in its "source"
field. Nothing is added from memory. A model only gets a section here once its own
Fujifilm document has been read; the page shows nothing for the others.

Each entry:
  intro     one or two sentences
  entries   list of (title, what is happening, what to do)
  stop      optional list of "stop and send it in" signs
  source    the Fujifilm document the entry is based on
  official  True only when Fujifilm itself published a service notice for the model
"""

BULLETINS = {
    "fujinon-xa99x8-4besm": {
        "intro": "We found no Fujifilm service notice for the XA99x8.4BESM. These notes come from Fujifilm's own operation manual for this lens and cover the problems that manual describes and how it says to deal with them.",
        "entries": [
            ("The lens does not respond right after power-up",
             "After power-up the stabilizer sets itself for about 10 seconds and the lens for a few seconds. The zoom then returns to where it was, and the lens controls do not work until that finishes.",
             "Wait for it to finish and do not pan or tilt the camera while the stabilizer sets up. A connected stabilizer control unit blinks its indicator during this time."),
            ("Focus drifts while zooming",
             "This points to the flange focal length being out of adjustment. It needs adjusting on first install and whenever the lens moves to a different camera.",
             "Turn macro off first, on the lens and on any remote macro unit. Adjust at the wide end with the F.f knob and at the tele end with the focus control, then repeat. If the servo adjustment will not work, the manual describes a manual F.f knob inside the lens. That one is a technician job."),
            ("The iris hunts (opens and closes by itself) on one camera",
             "The iris amplifier gain is too high for that camera.",
             "Set the camera's iris mode to AUTO, then have the iris trimmer set to the highest gain that does not hunt. This is an adjustment inside the lens."),
            ("The lens will not talk to the camera",
             "The lens ships set for cameras that support serial communication. Cameras that do not will not work with that setting. The camera type is also a switch setting, with a different setting for BVP-370 PAL cameras.",
             "Turn the serial-communication switch off for cameras without serial communication, and check the camera-type switch. Both are switches in the lens that a technician should set."),
            ("Weak or incorrect operation on a lens supporter",
             "On a Fujinon lens supporter the lens may not run correctly unless it is powered through its own power connector.",
             "Power it through the power source connector. The manual calls for 12 V DC at 3 A or more when the camera cannot supply enough."),
            ("Fogging or moisture inside the lens",
             "Moving the lens from a cold place into warm, humid air can fog it. The desiccant bags inside also wear out: Fujifilm says to replace them about twice a year in humid regions, and gelled desiccant means it is time.",
             "Let the lens acclimate before use. If it gets wet, cut the power, wipe the outside, and seal it with fresh desiccant in a vinyl bag for at least 3 hours."),
            ("The stabilizer switch seems to be ignored",
             "A connected stabilizer control unit overrides the switch on the lens.",
             "Check whether a control unit is connected. H+V corrects both directions, V corrects vertical only, OFF turns it off. STD suits shots that stay put, and HIGH suits pans and tilts."),
            ("The zoom is slower than expected",
             "The standard servo module takes about 1 second for its fastest zoom. The optional high-speed module takes about 0.6 second. This is not a fault.",
             "Use the high-speed module if you need the faster zoom. Use Fujinon-original accessories."),
        ],
        "stop": [
            "Smoke, a strange smell, an abnormal noise, or foreign matter in the lens: cut the power, take the lens off the camera, and do not use it.",
            "Fujifilm says to have the lens inspected at least once a year and not to open or modify it yourself.",
        ],
        "source": "Fujifilm operation manual for the FUJINON XA99x8.4BESM (asset.fujifilm.com).",
        "official": False,
        "image": ("/images/lens/box-eng-lens-repair.png", "Fujinon box lens on the bench at Tek Media Group"),
    },
    "fujinon-ua107x8-4besm": {
        "intro": "We found no Fujifilm service notice for the UA107x8.4BESM. These notes come from Fujifilm's LCD panel manual, which Fujifilm lists for this lens. The panel shows what the lens is doing, and its messages are the quickest way to tell a lens problem from a cable, controller or camera problem.",
        "entries": [
            ("The panel shows MT-NO",
             "No servo module is connected for that function (focus, zoom or iris).",
             "Check that the servo module is seated and connected. If it is, the module or its connection needs service."),
            ("The panel shows IDLE and the lens does not move",
             "No controller is connected, so the lens holds its current position.",
             "Check the demand cable and connector. The control field also shows DEMAND, PC, PAR-CAM or SER-CAM, which tells you what the lens thinks is controlling it."),
            ("Zoom speed is not what you expect",
             "The driver field shows NORMAL for the standard servo module and HIGH for the high-speed one.",
             "Compare what the panel shows with the module that is fitted."),
            ("The extender or stabilizer reading looks wrong",
             "The panel shows 1x with no extender, EXT for the standard 2x extender, and AUX for an optional one. The stabilizer line shows its values and the HIGH or STD mode. OFF means the stabilizer is off.",
             "Compare these readings with the switch positions. A dash on the stabilizer line means the lens reports no optical stabilizer."),
            ("The lens acts up after a settings change",
             "Settings made in the panel menus can be saved to and loaded from USB memory.",
             "Press the RESET-SYSTEM switch to restart the lens. If that does not help, the manual says to restore the factory settings: open the SETTING menu in 2MENU, choose DEFAULT-FACTORY, then START."),
            ("Saving or loading settings fails",
             "MEM-NO means no USB memory is connected, HOST-NO means the USB port is not in HOST mode, FILE-NO means there is no matching settings file, and PROCESSING means it is still working.",
             "Fix the cause shown. Do not insert or remove the USB memory while the port is in HOST mode."),
        ],
        "stop": [
            "If the problem remains after RESET-SYSTEM and the factory-settings reset, the manual says to contact the manufacturer's support agency. That is when to send the lens in.",
        ],
        "source": "Fujifilm Box Lens LCD Panel User Manual (asset.fujifilm.com), listed by Fujifilm with the UA107x8.4BESM.",
        "official": False,
        "image": ("/images/lens/lens-repair-work-environment.jpg", "Broadcast lens being serviced in the Tek Media Group clean room"),
    },
}


# Very similar models share one set of notes. The notes come from the Fujifilm
# document of the "base" model; each member page says so and links to the others.
FAMILIES = {
    "xa-besm-field": {
        "name": "XA-series BESM field lenses",
        "base": "fujinon-xa99x8-4besm",
        "members": {
            "fujinon-xa99x8-4besm": None,
            "fujinon-xa101x8-9besm": ("/images/lens/box-eng-lens-repair-upside.png", "Fujinon field lens on the bench at Tek Media Group"),
            "fujinon-xa88x8-8besm": ("/images/lens/professional-camera-lens-repair.jpg", "Professional broadcast lens repair at Tek Media Group"),
            "fujinon-xa66x9-3besm": ("/images/lens/lens-servo-repair.webp", "Fujinon lens servo repair at Tek Media Group"),
        },
    },
}


def get_bulletin(slug, names):
    """Own entry first; otherwise the shared family entry. names: slug -> model name."""
    if slug in BULLETINS:
        own = dict(BULLETINS[slug])
        for fam in FAMILIES.values():
            if slug in fam["members"]:
                own["family"] = [(s, names.get(s, s)) for s in fam["members"] if s != slug]
        return own
    for fam in FAMILIES.values():
        if slug in fam["members"]:
            base = dict(BULLETINS[fam["base"]])
            base_name = names.get(fam["base"], fam["base"])
            me = names.get(slug, slug)
            base["intro"] = (f"We found no Fujifilm service notice for the {me}. It is in the same family as the "
                             f"{base_name}, so it shares these notes, which come from Fujifilm's operation manual "
                             f"for the {base_name}. Settings and values on your lens can differ, so check its own label and manual.")
            base["source"] = f"Fujifilm operation manual for the {base_name} (asset.fujifilm.com), shared across the {fam['name']} below."
            base["image"] = fam["members"][slug] or base.get("image")
            base["family"] = [(s, names.get(s, s)) for s in fam["members"] if s != slug]
            return base
    return None
