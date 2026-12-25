"""Which season it is on any day of the year, so the school looks right outside (snow, flowers, falling leaves). The stories are about the school."""
import datetime as dt

LOOKS = ("christmas", "winter", "spring", "summer", "fall", "halloween")


def easter(y: int) -> dt.date:
    a, b, c = y % 19, y // 100, y % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    q = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * q) // 451
    return dt.date(y, (h + q - 7 * m + 114) // 31, (h + q - 7 * m + 114) % 31 + 1)


def of(day: dt.date) -> dict:
    """{"look": how the street looks, "name": what it is, "about": what the stories are about}"""
    k, e = (day.month, day.day), easter(day.year)
    thanks = dt.date(day.year, 11, 22 + (3 - dt.date(day.year, 11, 1).weekday()) % 7)
    found = lambda look, name, about: {"look": look, "name": name, "about": about}
    if (12, 1) <= k <= (12, 26):
        return found("christmas", "Christmas", "Christmas: Santa, elves, reindeer, the naughty list, gifts nobody wanted, trees, lights, snowmen, gingerbread, cookies, carols, ugly sweaters, chimneys, family visits")
    if k >= (12, 27) or k <= (1, 3):
        return found("winter", "New Year", "New Year: the countdown, midnight, resolutions that come true, the last minute of the year, giving gifts back, a new calendar, staying awake, snow")
    if (2, 5) <= k <= (2, 14):
        return found("winter", "Valentine's Day", "Valentine's week, only silly: hearts, chocolate, cards for the wrong person, everybody likes the wrong thing (no real romance), snow")
    if k <= (3, 5):
        return found("winter", "winter", "deep winter: snow days, snowball fights, ice, frozen things, sleds, hot chocolate, lost gloves, snowmen that wake up, a town that is too cold")
    if (3, 12) <= k <= (3, 17):
        return found("spring", "St. Patrick's Day", "St. Patrick's Day and early spring: luck, gold at the end of the rainbow, everything green, mud, wind")
    if e - dt.timedelta(days=12) <= day <= e:
        return found("spring", "Easter", "Easter time: eggs hidden in impossible places, giant bunnies, chocolate, spring flowers (nothing religious)")
    if k <= (5, 31):
        return found("spring", "spring", "spring: flowers that grow too fast, rain, puddles, birds, allergies, spring cleaning, April pranks, picnics, bees")
    if (6, 28) <= k <= (7, 4):
        return found("summer", "the Fourth of July", "the Fourth of July: barbecue, parades, big colorful lights in the sky, heat, watermelon (nobody handles fireworks)")
    if (8, 18) <= k <= (9, 10):
        return found("summer" if k < (9, 1) else "fall", "back to school", "back to school: the last day of summer, new shoes, the school hallway, lockers, lunch, a teacher with a secret, lost homework")
    if (6, 1) <= k <= (8, 17):
        return found("summer", "summer", "summer: the beach, ice cream, heat that melts things, pools, vacation, sunburn, mosquitoes, lemonade, no school, road trips")
    if (10, 1) <= k <= (10, 31):
        return found("halloween", "Halloween", "Halloween: costumes that become real, pumpkins, candy, silly ghosts, a haunted house, a skeleton who lost something (funny scary, nothing cruel)")
    if thanks - dt.timedelta(days=14) <= day <= thanks:
        return found("fall", "Thanksgiving", "Thanksgiving: a turkey who refuses, family at one table, pie, leftovers that never end, football, falling leaves")
    if day.month == 11 and day > thanks:
        return found("winter", "the first snow", "the first snow, crazy sales, too many leftovers, everybody puts up lights too early")
    return found("fall", "fall", "fall: leaves that fall up, raking, sweaters, wind, apples, scarecrows, dark evenings, school")
