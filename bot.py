import os
import random
import logging
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters

# লোড environment variables
load_dotenv()

# লগিং কনফিগারেশন
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# গেম ডেটা ক্লাস
class Player:
    def __init__(self, user_id, name):
        self.user_id = user_id
        self.name = name
        self.money = 1000
        self.health = 100
        self.respect = 0
        self.level = 1
        self.location = "downtown"
        self.weapons = ["Knife"]
        self.cars = []
        self.missions_completed = []
        self.last_action = datetime.now()
    
    def to_dict(self):
        return {
            "user_id": self.user_id,
            "name": self.name,
            "money": self.money,
            "health": self.health,
            "respect": self.respect,
            "level": self.level,
            "location": self.location,
            "weapons": self.weapons,
            "cars": self.cars,
            "missions_completed": self.missions_completed,
            "last_action": self.last_action.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data):
        player = cls(data["user_id"], data["name"])
        player.money = data["money"]
        player.health = data["health"]
        player.respect = data["respect"]
        player.level = data["level"]
        player.location = data["location"]
        player.weapons = data["weapons"]
        player.cars = data["cars"]
        player.missions_completed = data["missions_completed"]
        player.last_action = datetime.fromisoformat(data["last_action"])
        return player

# গেম ডেটা
locations = {
    "downtown": {
        "name": "Downtown",
        "description": "You're in the heart of the city. Skyscrapers tower above you, and the streets are filled with opportunities... and dangers.",
        "actions": ["rob_bank", "car_theft", "visit_bar", "go_to_hideout", "go_to_garage"]
    },
    "hideout": {
        "name": "Your Hideout",
        "description": "A rundown apartment that serves as your base of operations. It's not much, but it's home.",
        "actions": ["rest", "plan_heist", "go_to_downtown", "go_to_garage"]
    },
    "garage": {
        "name": "Garage",
        "description": "Your personal garage. Here you can buy cars and see your collection.",
        "actions": ["buy_car", "view_cars", "go_to_downtown", "go_to_hideout"]
    }
}

missions = {
    "first_mission": {
        "name": "The Getaway Car",
        "giver": "Lance",
        "description": "Steal a sports car from downtown and bring it to the hideout.",
        "reward_money": 2000,
        "reward_respect": 10,
        "requirements": {"level": 1},
        "location": "downtown"
    },
    "bank_heist": {
        "name": "Bank Heist",
        "giver": "Ricardo",
        "description": "Rob the downtown bank. You'll need a crew and weapons.",
        "reward_money": 5000,
        "reward_respect": 25,
        "requirements": {"level": 3, "weapons": ["Pistol"]},
        "location": "downtown"
    }
}

cars_for_sale = [
    {"name": "Banshee", "price": 15000, "speed": 90},
    {"name": "Infernus", "price": 25000, "speed": 95},
    {"name": "Cheetah", "price": 35000, "speed": 98}
]

weapons_for_sale = [
    {"name": "Pistol", "price": 2000, "damage": 20},
    {"name": "Shotgun", "price": 5000, "damage": 40},
    {"name": "AK-47", "price": 10000, "damage": 60}
]

# গ্লোবাল ভেরিয়েবল
players = {}

# হেল্পার ফাংশন
def get_player(user_id, name):
    if user_id not in players:
        players[user_id] = Player(user_id, name)
    return players[user_id]

def save_game():
    # এখানে ডেটাবেস বা ফাইলে সেভ করার লজিক যোগ করুন
    pass

def create_location_keyboard(location_name):
    location = locations[location_name]
    keyboard = []
    
    for action in location["actions"]:
        if action == "rob_bank":
            keyboard.append([InlineKeyboardButton("🏦 Rob Bank", callback_data="action_rob_bank")])
        elif action == "car_theft":
            keyboard.append([InlineKeyboardButton("🚗 Steal Car", callback_data="action_car_theft")])
        elif action == "visit_bar":
            keyboard.append([InlineKeyboardButton("🍻 Visit Bar", callback_data="action_visit_bar")])
        elif action == "go_to_hideout":
            keyboard.append([InlineKeyboardButton("🏠 Go to Hideout", callback_data="action_go_to_hideout")])
        elif action == "go_to_downtown":
            keyboard.append([InlineKeyboardButton("🏙️ Go to Downtown", callback_data="action_go_to_downtown")])
        elif action == "go_to_garage":
            keyboard.append([InlineKeyboardButton("🔧 Go to Garage", callback_data="action_go_to_garage")])
        elif action == "rest":
            keyboard.append([InlineKeyboardButton("💤 Rest", callback_data="action_rest")])
        elif action == "plan_heist":
            keyboard.append([InlineKeyboardButton("🎯 Plan Heist", callback_data="action_plan_heist")])
        elif action == "buy_car":
            keyboard.append([InlineKeyboardButton("💰 Buy Car", callback_data="action_buy_car")])
        elif action == "view_cars":
            keyboard.append([InlineKeyboardButton("📋 View My Cars", callback_data="action_view_cars")])
    
    # সর্বদা দেখুন স্ট্যাটাস এবং ইনভেন্টরি বাটন
    keyboard.append([
        InlineKeyboardButton("💰 Status", callback_data="action_status"),
        InlineKeyboardButton("🎒 Inventory", callback_data="action_inventory")
    ])
    
    return InlineKeyboardMarkup(keyboard)

# কমান্ড হ্যান্ডলার
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    player = get_player(user.id, user.first_name)
    
    welcome_text = (
        f"🏙️ Welcome to *Telegram City*, {player.name}!\n\n"
        "You're a small-time crook trying to make it big in this criminal underworld. "
        "Complete missions, earn money and respect, and build your criminal empire!\n\n"
        "Use the buttons below to navigate the city and take actions. Good luck!"
    )
    
    await update.message.reply_text(
        welcome_text,
        parse_mode='Markdown',
        reply_markup=create_location_keyboard(player.location)
    )

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    player = get_player(query.from_user.id, query.from_user.first_name)
    
    status_text = (
        f"📊 *Your Status*\n\n"
        f"💵 Money: ${player.money}\n"
        f"❤️ Health: {player.health}/100\n"
        f"⭐ Respect: {player.respect}\n"
        f"📈 Level: {player.level}\n"
        f"📍 Location: {locations[player.location]['name']}\n\n"
        f"Complete missions to earn more money and respect!"
    )
    
    await query.edit_message_text(
        status_text,
        parse_mode='Markdown',
        reply_markup=create_location_keyboard(player.location)
    )

async def inventory(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    player = get_player(query.from_user.id, query.from_user.first_name)
    
    weapons_text = ", ".join(player.weapons) if player.weapons else "None"
    cars_text = ", ".join(player.cars) if player.cars else "None"
    
    inventory_text = (
        f"🎒 *Your Inventory*\n\n"
        f"🔫 Weapons: {weapons_text}\n"
        f"🚗 Cars: {cars_text}\n\n"
        f"Visit different locations to acquire new items!"
    )
    
    await query.edit_message_text(
        inventory_text,
        parse_mode='Markdown',
        reply_markup=create_location_keyboard(player.location)
    )

# অ্যাকশন হ্যান্ডলার
async def handle_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user = query.from_user
    player = get_player(user.id, user.first_name)
    action = query.data
    
    # লোকেশন পরিবর্তন
    if action == "action_go_to_downtown":
        player.location = "downtown"
        response = locations["downtown"]["description"]
    
    elif action == "action_go_to_hideout":
        player.location = "hideout"
        response = locations["hideout"]["description"]
    
    elif action == "action_go_to_garage":
        player.location = "garage"
        response = locations["garage"]["description"]
    
    # অ্যাকশনগুলি
    elif action == "action_rob_bank":
        if player.level < 3:
            response = "You're not experienced enough to rob a bank! Reach level 3 first."
        elif "Pistol" not in player.weapons:
            response = "You need a gun to rob a bank! Get a pistol first."
        else:
            success = random.random() > 0.4  # 60% success rate
            if success:
                money_stolen = random.randint(3000, 7000)
                player.money += money_stolen
                player.respect += 15
                response = f"✅ Bank heist successful! You stole ${money_stolen} and gained 15 respect!"
            else:
                health_lost = random.randint(20, 50)
                player.health -= health_lost
                response = f"❌ Bank heist failed! You were shot by guards and lost {health_lost} health."
    
    elif action == "action_car_theft":
        success = random.random() > 0.3  # 70% success rate
        if success:
            car_models = ["Banshee", "Infernus", "Cheetah", "Stallion"]
            car_stolen = random.choice(car_models)
            player.cars.append(car_stolen)
            player.money += 500
            response = f"✅ You successfully stole a {car_stolen}! Added to your garage and earned $500."
        else:
            player.health -= 10
            response = "❌ Car theft failed! You were caught and beaten up. Lost 10 health."
    
    elif action == "action_visit_bar":
        cost = 100
        if player.money >= cost:
            player.money -= cost
            player.health = min(100, player.health + 30)
            info_chance = random.random()
            if info_chance > 0.7:
                response = f"🍻 You spent ${cost} at the bar, regained 30 health, and overheard some useful information about a bank job!"
            else:
                response = f"🍻 You spent ${cost} at the bar and regained 30 health."
        else:
            response = "You don't have enough money to visit the bar!"
    
    elif action == "action_rest":
        player.health = min(100, player.health + 50)
        response = "💤 You rested at your hideout and regained 50 health."
    
    elif action == "action_plan_heist":
        if player.level >= 2:
            potential_reward = random.randint(1000, 3000)
            player.money += potential_reward
            player.respect += 5
            response = f"🎯 You planned a successful heist and earned ${potential_reward} and 5 respect!"
        else:
            response = "You need to be at least level 2 to plan a heist."
    
    elif action == "action_buy_car":
        keyboard = []
        for car in cars_for_sale:
            if car["price"] <= player.money:
                keyboard.append([InlineKeyboardButton(
                    f"{car['name']} - ${car['price']}", 
                    callback_data=f"buy_{car['name'].lower()}"
                )])
        
        if not keyboard:
            response = "You can't afford any cars right now. Earn more money!"
            await query.edit_message_text(response, reply_markup=create_location_keyboard(player.location))
            return
        
        keyboard.append([InlineKeyboardButton("🔙 Back", callback_data="action_go_to_garage")])
        
        await query.edit_message_text(
            "🚗 Available Cars:\nSelect a car to purchase:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    elif action == "action_view_cars":
        if player.cars:
            cars_list = "\n".join([f"• {car}" for car in player.cars])
            response = f"🚗 Your Cars:\n{cars_list}"
        else:
            response = "You don't own any cars yet. Steal or buy one!"
    
    elif action.startswith("buy_"):
        car_name = action[4:].capitalize()
        car = next((c for c in cars_for_sale if c["name"].lower() == car_name.lower()), None)
        
        if car and car["price"] <= player.money:
            player.money -= car["price"]
            player.cars.append(car["name"])
            response = f"✅ You bought a {car['name']} for ${car['price']}!"
        else:
            response = "You can't afford this car or it's not available."
    
    else:
        response = "Unknown action. Please try again."
    
    # লেভেল আপ চেক
    if player.respect >= player.level * 25:
        player.level += 1
        response += f"\n\n🎉 Level up! You're now level {player.level}!"
    
    # হেলথ চেক
    if player.health <= 0:
        player.health = 50
        player.money = max(0, player.money - 500)
        response += "\n\n💀 You were hospitalized and lost $500!"
    
    player.last_action = datetime.now()
    save_game()
    
    await query.edit_message_text(
        response,
        parse_mode='Markdown',
        reply_markup=create_location_keyboard(player.location)
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "🏙️ *Telegram City Game Help*\n\n"
        "This is a criminal underworld simulation game where you complete missions, "
        "earn money and respect, and build your criminal empire!\n\n"
        "*Commands:*\n"
        "/start - Start or restart the game\n"
        "/help - Show this help message\n\n"
        "*How to Play:*\n"
        "• Use the buttons to navigate between locations\n"
        "• Perform actions to earn money and respect\n"
        "• Complete missions to level up\n"
        "• Buy cars and weapons to help with your crimes\n\n"
        "Good luck building your criminal empire!"
    )
    
    await update.message.reply_text(help_text, parse_mode='Markdown')

# এরর হ্যান্ডলার
async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.error(msg="Exception while handling update:", exc_info=context.error)
    
    if update and update.message:
        await update.message.reply_text(
            "An error occurred. Please try again or use /start to restart the game."
        )

# মেইন ফাংশন
def main():
    # বট টোকেন লোড করুন
    TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    if not TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN environment variable not set")
    
    # অ্যাপ্লিকেশন তৈরি করুন
    application = Application.builder().token(TOKEN).build()
    
    # কমান্ড হ্যান্ডলার যোগ করুন
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    
    # কলব্যাক কুয়েরি হ্যান্ডলার যোগ করুন
    application.add_handler(CallbackQueryHandler(handle_action, pattern="^action_"))
    application.add_handler(CallbackQueryHandler(handle_action, pattern="^buy_"))
    application.add_handler(CallbackQueryHandler(status, pattern="^action_status"))
    application.add_handler(CallbackQueryHandler(inventory, pattern="^action_inventory"))
    
    # এরর হ্যান্ডলার যোগ করুন
    application.add_error_handler(error_handler)
    
    # বট শুরু করুন
    print("Bot is running...")
    application.run_polling()

if __name__ == "__main__":
    main()
