"""
Snake Eater with PyTorch AI - Fixed Immediate Death Issue
"""

import pygame, sys, time, random
import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import os
import copy
from concurrent.futures import ThreadPoolExecutor, as_completed

# Difficulty settings
difficulty = 25

# Window size
frame_size_x = 720
frame_size_y = 480

# Colors (R, G, B)
black = pygame.Color(0, 0, 0)
white = pygame.Color(255, 255, 255)
red = pygame.Color(255, 0, 0)
green = pygame.Color(0, 255, 0)

# --- PyTorch Neural Network ---
class SnakeNN(nn.Module):
    def __init__(self, input_size, hidden_size, output_size):
        super(SnakeNN, self).__init__()
        self.fc1 = nn.Linear(input_size, hidden_size)
        self.relu = nn.ReLU()
        self.fc2 = nn.Linear(hidden_size, output_size)
        self.softmax = nn.Softmax(dim=1)  # Probabilities for actions

    def forward(self, x):
        out = self.fc1(x)
        out = self.relu(out)
        out = self.fc2(out)
        out = self.softmax(out)
        return out

# --- Hyperparameters ---
INPUT_SIZE = 5
HIDDEN_SIZE = 64
OUTPUT_SIZE = 4
LEARNING_RATE = 0.001
GAMMA = 0.9
MODEL_PATH = "snake_model.pth"
EPSILON = 1.0
EPSILON_DECAY = 0.001
MIN_EPSILON = 0.01
CLIP_GRADIENT = 1.0
NUM_SNAKES = 10  # Number of snakes
SPAWN_RADIUS = 100  # Radius around the center where snakes spawn
NUM_THREADS = 4 # Number of threads for parallel processing

# --- Reward weights ---
REWARD_EAT = 100  # Increase significantly
REWARD_CLOSE = 1.0
PENALTY_STEP = -0.1  # Encourage faster eating
PENALTY_WALL = -10
PENALTY_SELF = -10

# --- Helper Functions ---
def get_state(snake_pos, food_pos, snake_body, frame_size_x, frame_size_y, direction):
    distance_food_x = food_pos[0] - snake_pos[0]
    distance_food_y = food_pos[1] - snake_pos[1]

    danger_straight = is_collision(add_direction(snake_pos, direction), snake_body, frame_size_x, frame_size_y)
    danger_right = is_collision(add_direction(snake_pos, turn_right(direction)), snake_body, frame_size_x, frame_size_y)
    danger_left = is_collision(add_direction(snake_pos, turn_left(direction)), snake_body, frame_size_x, frame_size_y)

    state = [distance_food_x, distance_food_y, int(danger_straight), int(danger_right), int(danger_left)]
    return np.array(state, dtype=np.float32)

def add_direction(pos, direction):
    new_pos = list(pos)
    if direction == 'UP':
        new_pos[1] -= 10
    elif direction == 'DOWN':
        new_pos[1] += 10
    elif direction == 'LEFT':
        new_pos[0] -= 10
    elif direction == 'RIGHT':
        new_pos[0] += 10
    return new_pos

def is_collision(pos, snake_body, frame_size_x, frame_size_y):
    if pos[0] < 0 or pos[0] >= frame_size_x or pos[1] < 0 or pos[1] >= frame_size_y:
        return True
    if pos in snake_body[1:]:
        return True
    return False

def turn_right(direction):
    if direction == 'UP': return 'RIGHT'
    if direction == 'RIGHT': return 'DOWN'
    if direction == 'DOWN': return 'LEFT'
    if direction == 'LEFT': return 'UP'

def turn_left(direction):
    if direction == 'UP': return 'LEFT'
    if direction == 'LEFT': return 'DOWN'
    if direction == 'DOWN': return 'RIGHT'
    if direction == 'RIGHT': return 'UP'

def get_reward(snake_pos, food_pos, snake_body, frame_size_x, frame_size_y, ate_food, game_over):
    if game_over:
        reward = PENALTY_WALL if (snake_pos[0] < 0 or snake_pos[0] >= frame_size_x or snake_pos[1] < 0 or snake_pos[1] >= frame_size_y) else PENALTY_SELF
        return reward
    if ate_food:
        return REWARD_EAT

    distance_now = np.sqrt((snake_pos[0] - food_pos[0])**2 + (snake_pos[1] - food_pos[1])**2)
    distance_prev = np.sqrt((snake_pos[0] + (snake_pos[0]-snake_body[1][0]) - food_pos[0])**2 + (snake_pos[1] + (snake_pos[1]-snake_body[1][1]) - food_pos[1])**2)
    if distance_now < distance_prev:
        return REWARD_CLOSE
    else:
        return -REWARD_CLOSE / 2

    return PENALTY_STEP

def choose_action(state, model, epsilon):
    if random.random() < epsilon:
        return random.randint(0, OUTPUT_SIZE - 1)
    else:
        state = torch.from_numpy(state).float().unsqueeze(0).to(device)
        model.eval()
        with torch.no_grad():
            action_probs = model(state)
        model.train()
        action = torch.argmax(action_probs).item()
        return action

def update_model(model, optimizer, criterion, state, action, reward, next_state, done):
    state = torch.from_numpy(state).float().unsqueeze(0).to(device)
    next_state = torch.from_numpy(next_state).float().unsqueeze(0).to(device)
    reward = torch.tensor([reward], dtype=torch.float).to(device)
    done_mask = torch.tensor([done], dtype=torch.bool).to(device)

    q_values = model(state)
    next_q_values = model(next_state)

    target_q = q_values.clone()
    best_next_q = torch.max(next_q_values, dim=1)[0]
    target_q[0][action] = reward + GAMMA * best_next_q * (~done_mask)

    loss = criterion(q_values, target_q)

    optimizer.zero_grad()
    loss.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(), CLIP_GRADIENT)
    optimizer.step()

# Function to select the best model
def select_best_model(snake_data):
    # Calculate a score based on reward and penalty
    scored_snakes = [(data['total_reward'] + data['score'] * REWARD_EAT + data['total_penalty'], idx) for idx, data in enumerate(snake_data)]
    best_score, best_idx = max(scored_snakes)  # Select the snake with the highest score
    return best_idx

# Function to generate random spawn location near the center
def get_random_spawn_location(frame_size_x, frame_size_y, spawn_radius):
    center_x = frame_size_x // 2
    center_y = frame_size_y // 2

    while True:
        x = random.randint(center_x - spawn_radius, center_x + spawn_radius)
        y = random.randint(center_y - spawn_radius, center_y + spawn_radius)

        # Ensure the coordinates are multiples of 10
        x = (x // 10) * 10
        y = (y // 10) * 10
        
        # Must be inside the borders
        if 0 <= x < frame_size_x and 0 <= y < frame_size_y:
            return [x, y]

def process_snake(snake, main_model, frame_size_x, frame_size_y, criterion):
    if snake['dead']:
        return snake # Skip dead snakes

    # --- Get state, choose action, move snake ---
    state = get_state(snake['snake_pos'], snake['food_pos'], snake['snake_body'], frame_size_x, frame_size_y, snake['direction'])  # Pass snake's direction
    action = choose_action(state, main_model, snake['epsilon'])  # Use the main model

    if action == 0 and snake['direction'] != 'DOWN':
        snake['change_to'] = 'UP'
    elif action == 1 and snake['direction'] != 'UP':
        snake['change_to'] = 'DOWN'
    elif action == 2 and snake['direction'] != 'RIGHT':
        snake['change_to'] = 'LEFT'
    elif action == 3 and snake['direction'] != 'LEFT':
        snake['change_to'] = 'RIGHT'

    if snake['change_to'] == 'UP' and snake['direction'] != 'DOWN':
        snake['direction'] = 'UP'
    if snake['change_to'] == 'DOWN' and snake['direction'] != 'UP':
        snake['direction'] = 'DOWN'
    if snake['change_to'] == 'LEFT' and snake['direction'] != 'RIGHT':
        snake['direction'] = 'LEFT'
    if snake['change_to'] == 'RIGHT' and snake['direction'] != 'LEFT':
        snake['direction'] = 'RIGHT'

    if snake['direction'] == 'UP':
        snake['snake_pos'][1] -= 10
    if snake['direction'] == 'DOWN':
        snake['snake_pos'][1] += 10
    if snake['direction'] == 'LEFT':
        snake['snake_pos'][0] -= 10
    if snake['direction'] == 'RIGHT':
        snake['snake_pos'][0] += 10

    snake['snake_body'].insert(0, list(snake['snake_pos']))
    ate_food = False
    if snake['snake_pos'][0] == snake['food_pos'][0] and snake['snake_pos'][1] == snake['food_pos'][1]:
        snake['score'] += 1
        snake['food_spawn'] = False
        ate_food = True
    else:
        snake['snake_body'].pop()

    if not snake['food_spawn']:
        snake['food_pos'] = [random.randrange(1, (frame_size_x // 10)) * 10, random.randrange(1, (frame_size_y // 10)) * 10]
    snake['food_spawn'] = True

    # --- Check Game Over ---
    game_over = False
    if snake['snake_pos'][0] < 0 or snake['snake_pos'][0] >= frame_size_x or snake['snake_pos'][1] < 0 or snake['snake_pos'][1] >= frame_size_y:
        game_over = True
    for block in snake['snake_body'][1:]:
        if snake['snake_pos'][0] == block[0] and snake['snake_pos'][1] == block[1]:
            game_over = True

    if game_over:
        snake['dead'] = True
        return snake  # Skip updating dead snakes

    # --- Get reward and Update Model ---
    reward = get_reward(snake['snake_pos'], snake['food_pos'], snake['snake_body'], frame_size_x, frame_size_y, ate_food, game_over)

    if reward > 0:
        snake['total_reward'] += reward
    else:
        snake['total_penalty'] += reward

    next_state = get_state(snake['snake_pos'], snake['food_pos'], snake['snake_body'], frame_size_x, frame_size_y, snake['direction'])  # Pass snake's direction

    # Update epsilon (moved before update_model)
    snake['epsilon'] = max(MIN_EPSILON, snake['epsilon'] - EPSILON_DECAY)

    # Create copies of the model and optimizer
    local_model = copy.deepcopy(main_model)
    local_optimizer = optim.Adam(local_model.parameters(), lr=LEARNING_RATE)

    update_model(local_model, local_optimizer, criterion, state, action, reward, next_state, game_over)  # Use local model and optimizer

    # Store the updated weights for later averaging
    snake['updated_weights'] = local_model.state_dict()

    return snake

# --- Game Loop ---
def game(game_window, fps_controller, criterion):
    global snake_pos, snake_body, food_pos, food_spawn, direction, change_to, score

    # Initialize multiple snakes
    snakes = []
    for i in range(NUM_SNAKES):
        # Get random spawn location
        spawn_location = get_random_spawn_location(frame_size_x, frame_size_y, SPAWN_RADIUS)

        # Ensure that the initial body is within the frame
        initial_body = [spawn_location, [spawn_location[0] - 10, spawn_location[1]], [spawn_location[0] - 20, spawn_location[1]]]
        
        # Ensure all body parts are inside the frame
        initial_body = [[x, y] for x, y in initial_body if 0 <= x < frame_size_x and 0 <= y < frame_size_y]
        
        snakes.append({
            'id': i, # Assign unique ID
            'snake_pos': spawn_location,
            'snake_body': initial_body,
            'food_pos': [random.randrange(1, (frame_size_x // 10)) * 10, random.randrange(1, (frame_size_y // 10)) * 10],
            'food_spawn': True,
            'direction': 'RIGHT',
            'change_to': 'RIGHT',
            'score': 0,
            'total_reward': 0,
            'total_penalty': 0,
            'model': SnakeNN(INPUT_SIZE, HIDDEN_SIZE, OUTPUT_SIZE).to(device),
            'optimizer': optim.Adam(SnakeNN(INPUT_SIZE, HIDDEN_SIZE, OUTPUT_SIZE).parameters(), lr=LEARNING_RATE),  # Optimizer instance
            'epsilon': EPSILON,  # Initial epsilon value
            'dead': False,  # Flag to indicate if snake is dead
            'updated_weights': None # Place to store updated weights from the training
        })

    # Initialize the main model and optimizer
    main_model = SnakeNN(INPUT_SIZE, HIDDEN_SIZE, OUTPUT_SIZE).to(device)
    main_optimizer = optim.Adam(main_model.parameters(), lr=LEARNING_RATE)

    # Load Model if Exists
    if os.path.exists(MODEL_PATH):
        main_model.load_state_dict(torch.load(MODEL_PATH))
        print("Loaded existing model from", MODEL_PATH)
    else:
        print("No existing model found. Starting from scratch.")

    episodes = 0

    frame_count = 0
    max_frames = 500

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                # Save the main model before quitting
                torch.save(main_model.state_dict(), MODEL_PATH)
                print("Main model saved to", MODEL_PATH)
                pygame.quit()
                sys.exit()

        # Check if all snakes are dead
        if all(snake['dead'] for snake in snakes):
            episodes += 1
            print(f"All snakes are dead. Starting new episode {episodes}")

            # Select the best model
            best_snake_idx = select_best_model(snakes)
            best_snake = snakes[best_snake_idx]
            print(f"Snake {best_snake_idx} had the best performance (Score: {best_snake['score']}, Total Reward: {best_snake['total_reward']:.2f}, Total Penalty: {best_snake['total_penalty']:.2f}).  Using its model for the next generation.")

            # Load the best snake's model to the main model
            main_model.load_state_dict(best_snake['model'].state_dict())

            # Reset all snakes with the best model and reset stats
            for i, snake in enumerate(snakes):
                # Get random spawn location
                spawn_location = get_random_spawn_location(frame_size_x, frame_size_y, SPAWN_RADIUS)

                # Ensure that the initial body is within the frame
                initial_body = [spawn_location, [spawn_location[0] - 10, spawn_location[1]], [spawn_location[0] - 20, spawn_location[1]]]
                
                # Ensure all body parts are inside the frame
                initial_body = [[x, y] for x, y in initial_body if 0 <= x < frame_size_x and 0 <= y < frame_size_y]
                
                snakes[i] = {
                    'id': i, # Assign unique ID
                    'snake_pos': spawn_location,
                    'snake_body': initial_body,
                    'food_pos': [random.randrange(1, (frame_size_x // 10)) * 10, random.randrange(1, (frame_size_y // 10)) * 10],
                    'food_spawn': True,
                    'direction': 'RIGHT',
                    'change_to': 'RIGHT',
                    'score': 0,
                    'total_reward': 0,
                    'total_penalty': 0,
                    'model': SnakeNN(INPUT_SIZE, HIDDEN_SIZE, OUTPUT_SIZE).to(device),
                    'optimizer': optim.Adam(SnakeNN(INPUT_SIZE, HIDDEN_SIZE, OUTPUT_SIZE).parameters(), lr=LEARNING_RATE),  # Optimizer instance
                    'epsilon': EPSILON,  # Initial epsilon value
                    'dead': False,  # Flag to indicate if snake is dead
                    'updated_weights': None # Place to store updated weights from the training
                }

                # Copy the weights from main_model to each snake's model
                snake['model'].load_state_dict(main_model.state_dict())  # Load the best model

            continue  # Start the next episode

        # --- Graphics ---
        game_window.fill(black)

        # --- Parallelized Snake Processing ---
        with ThreadPoolExecutor(max_workers=NUM_THREADS) as executor:
            futures = [executor.submit(process_snake, copy.deepcopy(snake), main_model, frame_size_x, frame_size_y, criterion) for snake in snakes if not snake['dead']]

            # Wait for all snakes to be processed and gather the results
            for future in as_completed(futures):
                updated_snake = future.result()
                # Find snake by ID
                for j, s in enumerate(snakes):
                    if s['id'] == updated_snake['id']:
                        snakes[j] = updated_snake
                        break

        # --- Average the weights and update the main model ---
        with torch.no_grad():
            # Initialize a dictionary to store the sum of weights
            weight_sums = {}
            valid_snake_count = 0

            # Iterate through the snakes and sum their weights
            for snake in snakes:
                if snake['dead'] or snake['updated_weights'] is None:
                    continue

                valid_snake_count += 1
                for name, param in snake['updated_weights'].items():
                    if name not in weight_sums:
                        weight_sums[name] = param.clone()
                    else:
                        weight_sums[name] += param

            # If there are valid snakes, average the weights
            if valid_snake_count > 0:
                for name in weight_sums:
                    weight_sums[name] /= valid_snake_count

                # Update the main model with the averaged weights
                main_model.load_state_dict(weight_sums)

        # --- Draw Snakes ---
        for i, snake in enumerate(snakes):
            if not snake['dead']: # Draw live snakes
                for pos in snake['snake_body']:
                    pygame.draw.rect(game_window, green, pygame.Rect(pos[0], pos[1], 10, 10))
                pygame.draw.rect(game_window, white, pygame.Rect(snake['food_pos'][0], snake['food_pos'][1], 10, 10))

        # Render additional info (display info for the first snake only)
        show_score(1, white, 'consolas', 20, game_window, snakes[0]['score'], frame_size_x)
        show_agent_info(game_window, snakes[0]['total_reward'], snakes[0]['total_penalty'], snakes[0]['epsilon'], frame_size_x)

        pygame.display.update()
        fps_controller.tick(difficulty)

# Function to render agent info
def show_agent_info(game_window, total_reward, total_penalty, epsilon, frame_size_x):
    font = pygame.font.SysFont('consolas', 15)

    reward_surface = font.render(f'Total Reward: {total_reward:.2f}', True, white)
    penalty_surface = font.render(f'Total Penalty: {total_penalty:.2f}', True, white)
    epsilon_surface = font.render(f'Epsilon: {epsilon:.2f}', True, white)

    reward_rect = reward_surface.get_rect()
    penalty_rect = penalty_surface.get_rect()
    epsilon_rect = epsilon_surface.get_rect()

    reward_rect.topleft = (10, 35)
    penalty_rect.topleft = (10, 55)
    epsilon_rect.topleft = (10, 75)

    game_window.blit(reward_surface, reward_rect)
    game_window.blit(penalty_surface, penalty_rect)
    game_window.blit(epsilon_surface, epsilon_rect)

# Game Over
def game_over(game_window, score, frame_size_x, frame_size_y):
    my_font = pygame.font.SysFont('times new roman', 90)
    game_over_surface = my_font.render('YOU DIED', True, red)
    game_over_rect = game_over_surface.get_rect()
    game_over_rect.midtop = (frame_size_x/2, frame_size_y/4)
    game_window.fill(black)
    game_window.blit(game_over_surface, game_over_rect)
    show_score(0, red, 'times', 20, game_window, score, frame_size_x, frame_size_y)
    pygame.display.flip()
    time.sleep(3)
    pygame.quit()
    sys.exit()

# Score
def show_score(choice, color, font, size, game_window, score, frame_size_x, frame_size_y=None):
    score_font = pygame.font.SysFont(font, size)
    score_surface = score_font.render('Score : ' + str(score), True, color)
    score_rect = score_surface.get_rect()
    if choice == 1:
        score_rect.midtop = (frame_size_x/10, 15)
    else:
        score_rect.midtop = (frame_size_x/2, frame_size_y/1.25)
    game_window.blit(score_surface, score_rect)

if __name__ == '__main__':
    pygame.init()
    pygame.display.set_caption('Snake Eater AI')
    game_window = pygame.display.set_mode((frame_size_x, frame_size_y))
    fps_controller = pygame.time.Clock()

    # Initialize device here, outside the loop
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print("Device:", device)
    device = torch.device(device)
    criterion = nn.MSELoss() # Define criterion here

    while True:
        game(game_window, fps_controller, criterion) # Pass criterion to game
