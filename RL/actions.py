from Game.models import Move

ACTIONS = [(0,), (1,), (2,), (3,), (0,1), (0,2), (0,3), (1,2), (1,3), (2,3)]

def move_to_action(move):
    for position, action in enumerate(ACTIONS):
        if action == move.piece_ids:
            return position

def action_to_move(player_id, action):
    return Move(player_id, ACTIONS[action])

def action_mask(moves):
    mask = [False] * 10

    for move in moves:
        action = move_to_action(move)
        mask[action] = True

    return mask


