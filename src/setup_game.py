from global_definitions import (all_countries_available, all_countries_in_game,
                                country_name_list, all_players)
from backend_game import connect_neighboring_countries
from country import *
from main_window import MainWindow
from player import Player



def setup_the_game(continent_list: list[str] = [],
                   list_of_players: list[Player] = [],
                   number_of_rounds: int = -1,
                   number_of_rerolls: int = 0,
                   ):
    
    for country in all_countries_available:
        if country.continent_name in continent_list:
            all_countries_in_game.append(country)

    all_countries_in_game.append(Unknown_country)

    for country in all_countries_in_game:
        country_name_list.append(country.name)

    connect_neighboring_countries(all_countries_in_game)
    
    # assigns the countries all the local attributes
    # for country in all_countries_in_game:
    #     country.dict_of_attributes = my_property_dict[country.name]

    if list_of_players == []:
        return None

    for player in all_players.values():
        player.rerolls_left = number_of_rerolls
