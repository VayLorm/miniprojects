import pygame, sys, time, random
import torch
import torch.nn as nn
import torch.optim as optim
import matplotlib.pyplot as plt
import os
import numpy as np

# Параметры игры
difficulty = 60
frame_size_x = 300  # 15 * 20
frame_size_y = 300  # 15 * 20
GRID_SIZE = 20
GRID_WIDTH = frame_size_x // GRID_SIZE
GRID_HEIGHT = frame_size_y // GRID_SIZE
NUM_SNAKES = 12
TRAINING_MODE = True  # Set to False to watch the trained agent play

# Цвета
black = pygame.Color(0, 0, 0)
white = pygame.Color(255, 255, 255)
red = pygame.Color(255, 0, 0)
green = pygame.Color(0, 255, 0)

# DQN модель (теперь просто перцептрон)
class SnakeNN(nn.Module):
    def __init__(self, input_size, hidden1, hidden2, output_size):
        super(SnakeNN, self).__init__()
        self.fc1 = nn.Linear(input_size, hidden1)
        self.relu1 = nn.ReLU()
        self.fc2 = nn.Linear(hidden1, hidden2)
        self.relu2 = nn.ReLU()
        self.fc3 = nn.Linear(hidden2, output_size)

    def forward(self, x):
        x = self.relu1(self.fc1(x))
        x = self.relu2(self.fc2(x))
        x = self.fc3(x)
        return x

# Функция инициализации змеи
def init_snake():
    snake_pos = [GRID_WIDTH // 2 * GRID_SIZE, GRID_HEIGHT // 2 * GRID_SIZE]
    snake_body = [list(snake_pos)]
    return snake_pos, snake_body

# Функция инициализации еды
def init_food(snake_body):
    while True:
        food_pos = [random.randrange(0, GRID_WIDTH) * GRID_SIZE, random.randrange(0, GRID_HEIGHT) * GRID_SIZE]
        if food_pos not in snake_body:
            break
    return food_pos

# Функция получения состояния игры (сенсоры из статьи)
def get_state(snake_head, snake_body, food_pos, frame_size_x, frame_size_y):
    state = []

    # Distances to objects in 4 directions (wall, food, body)
    directions = [(0, -1), (0, 1), (-1, 0), (1, 0)]  # Up, Down, Left, Right

    for dx, dy in directions:
        # Wall
        dist_wall = 0
        x, y = snake_head[0], snake_head[1]
        while 0 <= x < frame_size_x and 0 <= y < frame_size_y:
            x += dx
            y += dy
            dist_wall += 1
            if x < 0 or x >= frame_size_x or y < 0 or y >= frame_size_y:
                dist_wall = dist_wall * GRID_SIZE
                state.append(dist_wall)
                break
        # Food
        dist_food = 0
        x, y = snake_head[0], snake_head[1]
        while 0 <= x < frame_size_x and 0 <= y < frame_size_y:
            x += dx
            y += dy
            dist_food += 1
            if x == food_pos[0] and y == food_pos[1]:
                dist_food = dist_food * GRID_SIZE
                state.append(dist_food)
                break
        # Body
        dist_body = 0
        x, y = snake_head[0], snake_head[1]
        while 0 <= x < frame_size_x and 0 <= y < frame_size_y:
            x += dx
            y += dy
            dist_body += 1
            if [x,y] in snake_body:
              dist_body = dist_body * GRID_SIZE
              state.append(dist_body)
              break
    # Sектор где находится яблоко
    if food_pos[1] < snake_head[1]:
        state.append(1)
    else:
        state.append(0)

    if food_pos[1] > snake_head[1]:
        state.append(1)
    else:
        state.append(0)

    if food_pos[0] < snake_head[0]:
        state.append(1)
    else:
        state.append(0)

    if food_pos[0] > snake_head[0]:
        state.append(1)
    else:
        state.append(0)

    # Manhattan distance to food
    dist_x = abs(food_pos[0] - snake_head[0])
    dist_y = abs(food_pos[1] - snake_head[1])
    state.append(dist_x)
    state.append(dist_y)
    
    # Let's fill it up to 20 elements
    while len(state) < 20:
        state.append(0)

    return torch.tensor(state, dtype=torch.float).to(device)

def game_over(snake_index, model):
    global snakes_pos, snakes_body, snakes_food, snakes_direction, episodes, episodes_rewards, all_moves
    global population, scores

    episodes_rewards[snake_index].append(snakes_scores[snake_index])
    all_moves[snake_index].append(snakes_moves[snake_index])
    scores[snake_index] = snakes_scores[snake_index]
    print(f"Snake {snake_index}: Episode: {episodes}, Score: {snakes_scores[snake_index]}, Moves: {snakes_moves[snake_index]}")

    # Re-initialize the snake that died
    snakes_pos[snake_index], snakes_body[snake_index] = init_snake()
    snakes_food[snake_index] = init_food(snakes_body[snake_index])
    snakes_scores[snake_index] = 0
    snakes_moves[snake_index] = 0
    snakes_direction[snake_index] = 'RIGHT'

    episodes += 1

def select_parents(population, scores, num_parents):
    """Select the best individuals as parents based on their scores."""
    # Sort the population based on their scores
    sorted_indices = np.argsort(scores)[::-1]  # Sort in descending order
    top_indices = sorted_indices[:num_parents]  # Take the top num_parents
    parents = [population[i] for i in top_indices]  # Select the parents
    return parents

def crossover(parents, offspring_size):
    """Create offspring by crossing over the parents."""
    offspring = []
    num_parents = len(parents)
    for i in range(offspring_size):
        # Select two parents randomly
        parent1 = random.choice(parents)
        parent2 = random.choice(parents)

        # Perform crossover (e.g., single-point crossover)
        crossover_point = random.randint(0, len(parent1) - 1)
        child = np.concatenate((parent1[:crossover_point], parent2[crossover_point:]))
        offspring.append(child)
    return offspring

def mutate(offspring, mutation_rate):
    """Apply mutation to the offspring."""
    for i in range(len(offspring)):
        for j in range(len(offspring[i])):
            if random.random() < mutation_rate:
                # Add a small random value to the gene
                offspring[i][j] += np.random.normal(0, 0.1)
    return offspring

def genetic_algorithm(population, scores, num_parents, offspring_size, mutation_rate):
    """Perform selection, crossover, and mutation to evolve the population."""
    parents = select_parents(population, scores, num_parents)
    offspring = crossover(parents, offspring_size)
    offspring = mutate(offspring, mutation_rate)
    return offspring

def update_model_weights(model, individual):
  """Update the model's weights with the given individual."""
  # Get the current weights
  current_weights = np.concatenate([param.data.cpu().numpy().flatten() for param in model.parameters()])
  # Check lengths
  if len(individual) != len(current_weights):
    raise ValueError("Individual length does not match the number of model parameters")
  # Set the new weights
  start = 0
  for param in model.parameters():
    end = start + param.numel()
    param.data = torch.from_numpy(individual[start:end].reshape(param.shape)).to(device).float()
    start = end

def get_model_weights(model):
  """Extract weights from the model"""
  return np.concatenate([param.data.cpu().numpy().flatten() for param in model.parameters()])

def save_metrics(losses, rewards, scores, episode):
    plt.figure(figsize=(12, 8))  # Adjusted figure size for better readability

    plt.subplot(3, 1, 1)  # Loss subplot
    plt.plot(losses)
    plt.title('Training Loss')
    plt.xlabel('Iteration')
    plt.ylabel('Loss')

    plt.subplot(3, 1, 2)  # Rewards subplot
    plt.plot(rewards)
    plt.title('Average Reward per Episode')
    plt.xlabel('Episode')
    plt.ylabel('Reward')

    plt.subplot(3, 1, 3)  # Scores subplot
    plt.plot(scores)
    plt.title('Average Score per Episode')
    plt.xlabel('Episode')
    plt.ylabel('Score')

    plt.tight_layout()  # Ensures subplots fit in the figure
    plt.savefig(f"metrics/metrics_ep{episode}.png")
    plt.close()

def load_model(model, filename="snake_model.pth"):
    """Load the model weights from a file."""
    if os.path.isfile(filename):
        model.load_state_dict(torch.load(filename, map_location=device))
        print(f"Model loaded from {filename}")
        return True
    else:
        print("No model found, starting from scratch.")
        return False

def save_model(model, filename="snake_model.pth"):
    """Save the model weights to a file."""
    torch.save(model.state_dict(), filename)
    print(f"Model saved to {filename}")

# Инициализация PyGame
check_errors = pygame.init()
if check_errors[1] > 0:
    print(f'[!] Had {check_errors[1]} errors when initialising game, exiting...')
    sys.exit(-1)
else:
    print('[+] Game successfully initialised')

# Create a font object (moved outside the loop)
pygame.font.init()
font = pygame.font.SysFont('consolas', 20)

# Initialise game window (ONLY IF not TRAINING_MODE)
if not TRAINING_MODE:
    pygame.display.set_caption('Snake Eater')
    game_window = pygame.display.set_mode((frame_size_x, frame_size_y))

fps_controller = pygame.time.Clock()

# Гиперпараметры
INPUT_SIZE = 20  # From article
HIDDEN1_SIZE = 12
HIDDEN2_SIZE = 8
OUTPUT_SIZE = 4
POPULATION_SIZE = 200
NUM_PARENTS = 50
MUTATION_RATE = 0.05
GENERATIONS = 1000
METRICS_SAVE_INTERVAL = 10
MODEL_SAVE_INTERVAL = 10 # SAVE MODEL EVERY 10 EPISODES

# Initialize the device
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# Initialize model
model = SnakeNN(INPUT_SIZE, HIDDEN1_SIZE, HIDDEN2_SIZE, OUTPUT_SIZE).to(device)

# LOAD MODEL
load_model(model)

# Initialize population
population = []
for _ in range(POPULATION_SIZE):
    weights = get_model_weights(model)
    individual = np.random.uniform(-1, 1, size=len(weights))
    population.append(individual)

# Параметры обучения и сохранения
scores = [0] * NUM_SNAKES
episodes_rewards = [[] for _ in range(NUM_SNAKES)]
all_moves = [[] for _ in range(NUM_SNAKES)]
losses = []
episodes = 0

# Initialize multiple snakes
snakes_pos = []
snakes_body = []
snakes_food = []
snakes_direction = []
snakes_scores = []
snakes_moves = []

for _ in range(NUM_SNAKES):
    snake_pos, snake_body = init_snake()
    snakes_pos.append(snake_pos)
    snakes_body.append(snake_body)
    snakes_food.append(init_food(snake_body))
    snakes_direction.append('RIGHT')
    snakes_scores.append(0)
    snakes_moves.append(0)

# Main training loop (if TRAINING_MODE is True)
if TRAINING_MODE:
    while episodes < GENERATIONS:
        # Genetic algorithm application
        population = genetic_algorithm(population, scores, NUM_PARENTS, POPULATION_SIZE, MUTATION_RATE)
        
        # Set weights to the population
        for snake_index in range(NUM_SNAKES):
            update_model_weights(model, population[snake_index])

        # Run game logic for each snake
        for snake_index in range(NUM_SNAKES):
            state = get_state(snakes_pos[snake_index], snakes_body[snake_index], snakes_food[snake_index], frame_size_x, frame_size_y)

            # Выбор действия с epsilon-greedy
            with torch.no_grad():
                q_values = model(state)
                action = torch.argmax(q_values).item()

            # Преобразование действия в направление
            if action == 0 and snakes_direction[snake_index] != 'DOWN':
                change_to = 'UP'
            elif action == 1 and snakes_direction[snake_index] != 'UP':
                change_to = 'DOWN'
            elif action == 2 and snakes_direction[snake_index] != 'RIGHT':
                change_to = 'LEFT'
            elif action == 3 and snakes_direction[snake_index] != 'LEFT':
                change_to = 'RIGHT'
            else:
                change_to = snakes_direction[snake_index]

            # Проверка допустимости направления
            if change_to == 'UP' and snakes_direction[snake_index] != 'DOWN':
                snakes_direction[snake_index] = 'UP'
            if change_to == 'DOWN' and snakes_direction[snake_index] != 'UP':
                snakes_direction[snake_index] = 'DOWN'
            if change_to == 'LEFT' and snakes_direction[snake_index] != 'RIGHT':
                snakes_direction[snake_index] = 'LEFT'
            if change_to == 'RIGHT' and snakes_direction[snake_index] != 'LEFT':
                snakes_direction[snake_index] = 'RIGHT'

            # Движение змейки
            if snakes_direction[snake_index] == 'UP':
                snakes_pos[snake_index][1] -= GRID_SIZE
            if snakes_direction[snake_index] == 'DOWN':
                snakes_pos[snake_index][1] += GRID_SIZE
            if snakes_direction[snake_index] == 'LEFT':
                snakes_pos[snake_index][0] -= GRID_SIZE
            if snakes_direction[snake_index] == 'RIGHT':
                snakes_pos[snake_index][0] += GRID_SIZE

            # Рост змейки
            snakes_body[snake_index].insert(0, list(snakes_pos[snake_index]))
            if snakes_pos[snake_index][0] == snakes_food[snake_index][0] and snakes_pos[snake_index][1] == snakes_food[snake_index][1]:
                snakes_scores[snake_index] += 1
                snakes_food[snake_index] = init_food(snakes_body[snake_index])

            else:
                snakes_body[snake_index].pop()
                

            # Проверка на столкновения
            if snakes_pos[snake_index][0] < 0 or snakes_pos[snake_index][0] >= frame_size_x or snakes_pos[snake_index][1] < 0 or snakes_pos[snake_index][1] >= frame_size_y:
                game_over(snake_index, model)
                continue

            for block in snakes_body[snake_index][1:]:
                if snakes_pos[snake_index][0] == block[0] and snakes_pos[snake_index][1] == block[1]:
                    game_over(snake_index, model)
                    continue

            snakes_moves[snake_index] += 1

        # Save metrics and plot every METRICS_SAVE_INTERVAL episodes
        if episodes % METRICS_SAVE_INTERVAL == 0 and episodes > 0:
            avg_rewards = [sum(rewards) / NUM_SNAKES for rewards in zip(*episodes_rewards)]
            save_metrics(losses, avg_rewards, scores, episodes)
            
            # Save Model every MODEL_SAVE_INTERVAL episodes
            if episodes % MODEL_SAVE_INTERVAL == 0:
                save_model(model)
    print("Training complete! Model saved.")
    save_model(model) # SAVE MODEL AT THE END
    

# Main game loop (if TRAINING_MODE is False)
else:
    # Initialize PyGame
    pygame.display.set_caption('Snake Eater')
    game_window = pygame.display.set_mode((frame_size_x, frame_size_y))

    #Initialize variables for one snake
    snake_pos, snake_body = init_snake()
    snake_food = init_food(snake_body)
    snake_direction = 'RIGHT'
    snake_score = 0
    
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                pygame.quit()
                sys.exit()
        # Get the state and make a prediction
        state = get_state(snake_pos, snake_body, snake_food, frame_size_x, frame_size_y)
        with torch.no_grad():
            q_values = model(state)
            action = torch.argmax(q_values).item()

        # Take action and update game state (same logic as before, but for one snake)
        if action == 0 and snake_direction != 'DOWN':
            change_to = 'UP'
        elif action == 1 and snake_direction != 'UP':
            change_to = 'DOWN'
        elif action == 2 and snake_direction != 'RIGHT':
            change_to = 'LEFT'
        elif action == 3 and snake_direction != 'LEFT':
            change_to = 'RIGHT'
        else:
            change_to = snake_direction

        if change_to == 'UP' and snake_direction != 'DOWN':
            snake_direction = 'UP'
        if change_to == 'DOWN' and snake_direction != 'UP':
            snake_direction = 'DOWN'
        if change_to == 'LEFT' and snake_direction != 'RIGHT':
            snake_direction = 'LEFT'
        if change_to == 'RIGHT' and snake_direction != 'LEFT':
            snake_direction = 'RIGHT'
        
        if snake_direction == 'UP':
            snake_pos[1] -= GRID_SIZE
        if snake_direction == 'DOWN':
            snake_pos[1] += GRID_SIZE
        if snake_direction == 'LEFT':
            snake_pos[0] -= GRID_SIZE
        if snake_direction == 'RIGHT':
            snake_pos[0] += GRID_SIZE
            
        snake_body.insert(0, list(snake_pos))
        if snake_pos[0] == snake_food[0] and snake_pos[1] == snake_food[1]:
            snake_score += 1
            snake_food = init_food(snake_body)
        else:
            snake_body.pop()

        # Check for collisions
        if snake_pos[0] < 0 or snake_pos[0] >= frame_size_x or snake_pos[1] < 0 or snake_pos[1] >= frame_size_y:
            print(f"Game Over! Score: {snake_score}")
            running = False  # Stop the game loop
        for block in snake_body[1:]:
            if snake_pos[0] == block[0] and snake_pos[1] == block[1]:
                print(f"Game Over! Score: {snake_score}")
                running = False  # Stop the game loop
                
        # Clear screen
        game_window.fill(black)
        # Draw snake
        for pos in snake_body:
            pygame.draw.rect(game_window, green, pygame.Rect(pos[0], pos[1], GRID_SIZE, GRID_SIZE))
        # Draw food
        pygame.draw.rect(game_window, white, pygame.Rect(snake_food[0], snake_food[1], GRID_SIZE, GRID_SIZE))
        # Вывод счета
        score_surface = font.render(f"Score: {snake_score}", True, white)
        game_window.blit(score_surface, (5, 5))
        
        pygame.display.update()
        fps_controller.tick(difficulty)
