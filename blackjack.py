import streamlit as st
import random
from enum import Enum

# Page config
st.set_page_config(page_title="Blackjack Game", layout="centered", initial_sidebar_state="collapsed")

# ==================== ENUMS & CONSTANTS ====================
class GameStatus(Enum):
    BETTING = "betting"
    PLAYING = "playing"
    DEALER_TURN = "dealer_turn"
    GAME_OVER = "game_over"

SUITS = ["♠", "♥", "♦", "♣"]
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]

# ==================== CARD & DECK LOGIC ====================
class Card:
    def __init__(self, suit, rank):
        self.suit = suit
        self.rank = rank
    
    def __str__(self):
        return f"{self.rank}{self.suit}"
    
    def value(self):
        if self.rank == "A":
            return 11
        elif self.rank in ["J", "Q", "K"]:
            return 10
        else:
            return int(self.rank)

class Deck:
    def __init__(self, num_decks=1):
        self.cards = []
        self.num_decks = num_decks
        self.create()
    
    def create(self):
        self.cards = []
        for _ in range(self.num_decks):
            for suit in SUITS:
                for rank in RANKS:
                    self.cards.append(Card(suit, rank))
        random.shuffle(self.cards)
    
    def draw(self):
        if len(self.cards) < 10:
            self.create()
        return self.cards.pop()

class Hand:
    def __init__(self):
        self.cards = []
    
    def add_card(self, card):
        self.cards.append(card)
    
    def get_value(self):
        value = 0
        aces = 0
        
        for card in self.cards:
            value += card.value()
            if card.rank == "A":
                aces += 1
        
        while value > 21 and aces > 0:
            value -= 10
            aces -= 1
        
        return value
    
    def is_blackjack(self):
        return len(self.cards) == 2 and self.get_value() == 21
    
    def bust(self):
        return self.get_value() > 21

# ==================== INITIALIZE SESSION STATE ====================
def init_session_state():
    defaults = {
        "balance": 1000,
        "current_bet": 0,
        "status": GameStatus.BETTING,
        "player_hand": Hand(),
        "dealer_hand": Hand(),
        "deck": Deck(),
        "message": "",
        "result": "",
        "game_history": []
    }
    
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

# ==================== GAME LOGIC ====================
def place_bet(amount):
    if amount <= 0:
        st.session_state.message = "Bet must be greater than 0"
    elif amount > st.session_state.balance:
        st.session_state.message = f"Insufficient balance! You have ${st.session_state.balance}"
    else:
        st.session_state.current_bet = amount
        st.session_state.balance -= amount
        st.session_state.status = GameStatus.PLAYING
        deal_cards()
        st.session_state.message = ""

def deal_cards():
    st.session_state.player_hand = Hand()
    st.session_state.dealer_hand = Hand()
    deck = st.session_state.deck
    
    st.session_state.player_hand.add_card(deck.draw())
    st.session_state.dealer_hand.add_card(deck.draw())
    st.session_state.player_hand.add_card(deck.draw())
    st.session_state.dealer_hand.add_card(deck.draw())
    
    if st.session_state.player_hand.is_blackjack():
        if st.session_state.dealer_hand.is_blackjack():
            end_game("Push! Both have Blackjack", st.session_state.current_bet)
        else:
            end_game("Blackjack! You win!", int(st.session_state.current_bet * 1.5) + st.session_state.current_bet)
    elif st.session_state.player_hand.bust():
        end_game("Bust! Dealer wins", 0)

def player_hit():
    st.session_state.player_hand.add_card(st.session_state.deck.draw())
    
    if st.session_state.player_hand.bust():
        end_game("Bust! Dealer wins", 0)
    elif st.session_state.player_hand.get_value() == 21:
        st.session_state.status = GameStatus.DEALER_TURN
        dealer_play()

def player_stand():
    st.session_state.status = GameStatus.DEALER_TURN
    dealer_play()

def dealer_play():
    while st.session_state.dealer_hand.get_value() < 17:
        st.session_state.dealer_hand.add_card(st.session_state.deck.draw())
    
    determine_winner()

def determine_winner():
    player_value = st.session_state.player_hand.get_value()
    dealer_value = st.session_state.dealer_hand.get_value()
    
    if st.session_state.dealer_hand.bust():
        end_game("Dealer busts! You win!", st.session_state.current_bet * 2)
    elif player_value > dealer_value:
        end_game("You win!", st.session_state.current_bet * 2)
    elif player_value < dealer_value:
        end_game("Dealer wins", 0)
    else:
        end_game("Push! It's a tie", st.session_state.current_bet)

def end_game(result_message, winnings):
    st.session_state.balance += winnings
    st.session_state.result = result_message
    st.session_state.game_history.append({
        "result": result_message,
        "bet": st.session_state.current_bet,
        "winnings": winnings
    })
    st.session_state.status = GameStatus.BETTING
    st.session_state.current_bet = 0

def new_game():
    st.session_state.player_hand = Hand()
    st.session_state.dealer_hand = Hand()
    st.session_state.status = GameStatus.BETTING
    st.session_state.result = ""
    st.session_state.message = ""
    st.session_state.current_bet = 0

# ==================== UI RENDERING ====================
st.title("🃏 Blackjack Game")
st.divider()

# Initialize session state
init_session_state()

# Display balance
col1, col2, col3 = st.columns([1, 1, 1])
with col1:
    st.metric("Balance", f"${st.session_state.balance}")
with col2:
    st.metric("Current Bet", f"${st.session_state.current_bet}")
with col3:
    if st.session_state.balance == 0:
        st.error("Game Over! No balance left.")

st.divider()

# Display hands
if st.session_state.status != GameStatus.BETTING or st.session_state.current_bet > 0:
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📍 Your Hand")
        player_cards = " ".join(str(card) for card in st.session_state.player_hand.cards)
        st.write(f"Cards: {player_cards}")
        st.write(f"Value: {st.session_state.player_hand.get_value()}")
    
    with col2:
        st.subheader("🎰 Dealer's Hand")
        if st.session_state.status == GameStatus.BETTING:
            st.write("Cards: [Hidden]")
            st.write("Value: [Hidden]")
        else:
            dealer_cards = " ".join(str(card) for card in st.session_state.dealer_hand.cards)
            st.write(f"Cards: {dealer_cards}")
            st.write(f"Value: {st.session_state.dealer_hand.get_value()}")
    
    st.divider()

# Display messages and results
if st.session_state.message:
    st.warning(st.session_state.message)

if st.session_state.result:
    if "win" in st.session_state.result.lower():
        st.success(st.session_state.result)
    elif "bust" in st.session_state.result.lower() and "dealer" not in st.session_state.result.lower():
        st.error(st.session_state.result)
    else:
        st.info(st.session_state.result)

# Game controls
if st.session_state.status == GameStatus.BETTING:
    st.subheader("Place Your Bet")
    col1, col2 = st.columns(2)
    
    with col1:
        bet_amount = st.number_input(
            "Bet amount ($):",
            min_value=1,
            max_value=st.session_state.balance,
            value=min(50, st.session_state.balance),
            step=10
        )
    
    with col2:
        st.write("")
        st.write("")
        if st.button("Place Bet", use_container_width=True, type="primary"):
            place_bet(bet_amount)
            st.rerun()

elif st.session_state.status == GameStatus.PLAYING:
    st.subheader("Make Your Move")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("Hit", use_container_width=True):
            player_hit()
            st.rerun()
    
    with col2:
        if st.button("Stand", use_container_width=True):
            player_stand()
            st.rerun()
    
    with col3:
        if st.button("New Game", use_container_width=True):
            new_game()
            st.rerun()

elif st.session_state.status == GameStatus.DEALER_TURN:
    st.info("Dealer is playing...")
    st.rerun()

elif st.session_state.status == GameStatus.GAME_OVER:
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Play Again", use_container_width=True, type="primary"):
            new_game()
            st.rerun()
    
    with col2:
        if st.button("Reset Game", use_container_width=True):
            init_session_state()
            st.rerun()

st.divider()

# Display game history
if st.session_state.game_history:
    st.subheader("📊 Game History")
    total_winnings = sum(g["winnings"] - g["bet"] for g in st.session_state.game_history)
    st.write(f"Total Profit/Loss: ${total_winnings:+}")
    
    with st.expander("View Details"):
        for i, game in enumerate(reversed(st.session_state.game_history), 1):
            st.write(f"**Game {len(st.session_state.game_history) - i + 1}**: {game['result']} | Bet: ${game['bet']} | Won: ${game['winnings']}")
