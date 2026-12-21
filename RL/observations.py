def observation(state, player_id):
    observation = []
    learner_index = -1

    for idx, player in enumerate(state.players):
        if player.player_id == player_id:
            learner_index = idx
            break

    curr_idx = learner_index
    for i in range(4):
        curr_player = state.players[curr_idx]

        for piece in curr_player.pieces:
            observation.append(piece.position / 57)

        curr_idx = (curr_idx + 1) % len(state.players)

    if state.dice_roll is None:
        observation.append(0)
    else:
        observation.append(state.dice_roll / 6)

    if len(state.remaining_rolls) == 2:
        observation.append(state.remaining_rolls[0] / 6)
        observation.append(state.remaining_rolls[1] / 6)
    elif len(state.remaining_rolls) == 1:
        observation.append(state.remaining_rolls[0] / 6)
        observation.append(0)
    else:
        observation.append(0)
        observation.append(0)

    return observation

