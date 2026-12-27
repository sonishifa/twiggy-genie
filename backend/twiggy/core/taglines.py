"""What Genie says on the home page, to suit the weather and the time of day."""

from collections.abc import Collection
from typing import NamedTuple

from twiggy.core.meals import MealPeriod
from twiggy.core.moment import Moment
from twiggy.core.weather import Feels


class Tagline(NamedTuple):
    text: str
    # The dish it names. Only people who can order that dish see the line.
    dish: str | None = None


FOR_WEATHER: dict[Feels, list[Tagline]] = {
    "cold": [
        Tagline("Sardi mein garam Dal Makhani, aur kya chahiye?", "Dal Makhani"),
        Tagline("Razai se mat niklo, khana darwaze tak aayega."),
        Tagline("Bahar thand, plate mein garam Aloo Paratha. Deal?", "Aloo Paratha"),
        Tagline("Haath jeb mein rakho, bas order bol do."),
        Tagline("Itni thand mein Rogan Josh hi heater hai.", "Rogan Josh"),
        Tagline("Kaanp kyun rahe ho? Kuch garam mangwa lo."),
    ],
    "cool": [
        Tagline("Halki sardi, garam Gulab Jamun. Perfect na?", "Gulab Jamun"),
        Tagline("Sweater tum pehno, khana main dekhta hoon."),
        Tagline("Sardi ka mausam, Dal Makhani ka mood.", "Dal Makhani"),
        Tagline("Meethi si thand hai, kuch garam ho jaye?"),
        Tagline("Is mausam mein Aloo Paratha toh banta hai.", "Aloo Paratha"),
        Tagline("Sardi mein bhookh zyada lagti hai. Sach mein."),
    ],
    "rainy": [
        Tagline("Baarish aur garma-garam Vada Pav?", "Vada Pav"),
        Tagline("Tum mat bheego, khana main mangwata hoon."),
        Tagline("Khidki, baarish aur Pav Bhaji.", "Pav Bhaji"),
        Tagline("Boondein bahar, garam khana andar."),
        Tagline("Baarish mein Veg Manchurian? Haan bolo.", "Veg Manchurian"),
        Tagline("Chhata rehne do, bas bhookh batao."),
    ],
    "hot": [
        Tagline("Uff, garmi! Fruit Custard ho jaye?", "Fruit Custard"),
        Tagline("Rasmalai khao, cool ho jao.", "Rasmalai"),
        Tagline("Itni garmi mein kitchen? Bilkul nahi."),
        Tagline("Pankha chalao, khana main dekhta hoon."),
        Tagline("Garmi mein halka khao: Sprouts Chaat?", "Sprouts Chaat"),
        Tagline("Garmi bahut hai. Kuch halka sa mangwa doon?"),
    ],
    "pleasant": [],
}
FOR_MEAL: dict[MealPeriod, list[Tagline]] = {
    MealPeriod.BREAKFAST: [
        Tagline("Good morning! Aaj nashte mein kya?"),
        Tagline("Subah ki shuruaat, Masala Dosa ke saath.", "Masala Dosa"),
        Tagline("Nashta skip? Mere hote hue nahi."),
        Tagline("Uth gaye? Idli Sambar bula raha hai.", "Idli Sambar"),
        Tagline("Pehle nashta, phir duniya."),
    ],
    MealPeriod.LUNCH: [
        Tagline("Lunch time! Aaj kya khaoge?"),
        Tagline("Kaam baad mein, Chole Bhature pehle.", "Chole Bhature"),
        Tagline("Dopahar ki bhookh ka ilaaj? Main hoon na."),
        Tagline("Ek Veg Thali, saari problem solve.", "Veg Thali"),
        Tagline("Dabba bhool gaye? Koi baat nahi."),
    ],
    MealPeriod.SNACK: [
        Tagline("Chhoti bhookh? Batao kya chahiye."),
        Tagline("Shaam ho gayi, Pani Puri time!", "Pani Puri"),
        Tagline("Dinner door hai, snack paas hai."),
        Tagline("Bhel Puri aur thodi gappe?", "Bhel Puri"),
        Tagline("Shaam ki bhookh ko ignore mat karo."),
    ],
    MealPeriod.DINNER: [
        Tagline("Dinner mein kya? Main ready hoon."),
        Tagline("Aaj khana banane ki chhutti."),
        Tagline("Din lamba tha? Butter Chicken ho jaye.", "Butter Chicken"),
        Tagline("Dinner, Paneer Butter Masala ke saath?", "Paneer Butter Masala"),
        Tagline("Bartan nahi dhone, bas order karo."),
    ],
    MealPeriod.LATE_NIGHT: [
        Tagline("Raat ki craving? Main jaag raha hoon."),
        Tagline("Neend nahi aa rahi? Kuch meetha try karo."),
        Tagline("Chupke se Egg Fried Rice?", "Egg Fried Rice"),
        Tagline("Sab so gaye, Genie nahi."),
        Tagline("Ek Gulab Jamun, phir good night.", "Gulab Jamun"),
    ],
}


def taglines(moment: Moment, possible_dishes: Collection[str]) -> list[str]:
    """Lines for right now, naming only dishes this person can order."""
    for_weather = FOR_WEATHER[moment.weather.feels] if moment.weather else []
    return [
        line.text
        for line in for_weather + FOR_MEAL[moment.period]
        if line.dish is None or line.dish in possible_dishes
    ]
