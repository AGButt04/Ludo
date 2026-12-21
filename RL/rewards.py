from Game.rules import has_won

def reward(state, player_id):
    if has_won(state, player_id):
        return 1

    for player in state.players:
        if has_won(state, player.player_id):
            return -1

    return 0