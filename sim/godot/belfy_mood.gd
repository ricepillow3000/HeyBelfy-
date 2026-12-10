class_name BelfyMood
extends RefCounted
# Belfy's pout meter. Same rules as ../python/belfy_mood.py. Keep the numbers in sync!
# Ignoring her never makes her sick or sad. She just gets more tsundere.

const POUT_PER_DAY := 12.0
const POUT_MAX := 100.0
const FORGIVE_START := 15.0
const FORGIVE_STEP := 2.0
const FORGIVE_MAX := 40.0
const CAME_BACK_DAYS := 1.0


static func pout_after(pout: float, days_away: float) -> float:
	return minf(POUT_MAX, pout + POUT_PER_DAY * maxf(0.0, days_away))


static func say_hi(pout: float, forgive: float, days_away: float) -> Vector2:
	if days_away >= CAME_BACK_DAYS:
		forgive = minf(FORGIVE_MAX, forgive + FORGIVE_STEP)
	return Vector2(maxf(0.0, pout_after(pout, days_away) - forgive), forgive) # x = pout, y = forgive


static func mood_name(pout: float) -> String:
	if pout >= 80.0:
		return "max tsundere"
	if pout >= 50.0:
		return "very tsundere"
	if pout >= 20.0:
		return "a little tsundere"
	return "cheerful"


static func target_for(vibe: String, pout: float) -> String:
	if vibe == "tired" or vibe == "frustrated":
		return "you"
	if vibe == "focused":
		return "desk"
	return "nest" if pout >= 50.0 and pout < 80.0 else "you"


static func turn_away(pout: float) -> float:
	# A peek away at a little tsundere, more at very, none at max (she comes over).
	if pout >= 20.0 and pout < 50.0:
		return 0.3
	if pout >= 50.0 and pout < 80.0:
		return 0.6
	return 0.0
