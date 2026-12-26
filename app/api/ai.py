
import logging
import re

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.auth import (
    get_current_user,
    bearer_scheme
)
from app.database import get_db
from app.models.user import User
from app.models.catalog import Restaurant, Dish
from app.schemas.ai import AIChatRequest, AIChatResponse
from app.services.ai_service import ai_service


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/ai",
    tags=["AI Assistant"]
)


# --------------------------------------------------
# ALLERGEN NORMALIZATION
# --------------------------------------------------

def normalize_allergens(allergens):
    aliases = {
        "milk": "dairy",
        "dairy": "dairy",
        "peanuts": "peanut",
        "peanut": "peanut",
        "soya": "soy",
        "soy": "soy",
        "eggs": "egg",
        "egg": "egg",
        "tree nuts": "tree_nut",
        "tree_nut": "tree_nut",
        "gluten": "gluten",
        "shellfish": "shellfish"
    }

    normalized = set()

    for allergen in allergens or []:
        value = str(allergen).strip().lower()

        if value:
            normalized.add(aliases.get(value, value))

    return normalized


# --------------------------------------------------
# DIETARY FILTERING
# --------------------------------------------------

def is_diet_allowed(diet, dish):
    diet = str(diet or "").strip().lower()
    veg_type = str(dish.veg_type or "").strip().lower()

    if diet == "veg":
        return veg_type == "veg"

    if diet == "jain":
        return veg_type == "veg" and dish.jain_friendly is True

    if diet == "eggetarian":
        return veg_type in ["veg", "egg"]

    if diet == "nonveg":
        return veg_type in ["veg", "egg", "nonveg"]

    return False


# --------------------------------------------------
# FILTER SAFE DISHES
# --------------------------------------------------

def filter_safe_dishes(results, user_diet, user_allergens):
    safe_dishes = []

    user_allergens = normalize_allergens(
        user_allergens or set()
    )

    for dish, restaurant in results:

        if not is_diet_allowed(user_diet, dish):
            continue

        if user_allergens and not dish.allergens:
            continue

        dish_allergens = normalize_allergens(
            dish.allergens
        )

        if user_allergens.intersection(dish_allergens):
            continue

        safe_dishes.append({
            "dish_id": dish.id,
            "dish": dish.name,
            "description": dish.description,
            "price": float(dish.price),
            "restaurant_id": restaurant.id,
            "restaurant": restaurant.name,
            "restaurant_rating": restaurant.rating,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "rating": dish.rating,
            "jain_friendly": dish.jain_friendly,
            "spice_level": dish.spice_level,
            "prep_minutes": dish.prep_minutes,
            "recorded_allergens": dish.allergens or [],
            "allergen_info_available": bool(dish.allergens)
        })

    return safe_dishes


# --------------------------------------------------
# BASE DISH NORMALIZATION
# --------------------------------------------------

def normalize_dish_name(dish_name):
    """
    Treat serving-size and menu variants as the same
    base dish.
    """

    variant_pattern = re.compile(
        r"\s*\((combo|regular|large|medium|small|"
        r"half|full|single|family|jumbo|special)\)\s*$",
        re.IGNORECASE
    )

    return variant_pattern.sub(
        "",
        dish_name.strip()
    ).strip().lower()


# --------------------------------------------------
# GEMINI RECOMMENDATION SELECTION
# --------------------------------------------------

def select_recommendations(candidates, message):
    """
    Gemini selects dish IDs only.

    Python:
    1. Removes duplicate base dishes per restaurant.
    2. Prefers the highest-rated variant.
    3. Prefers the cheaper variant when ratings are equal.
    4. Validates every ID returned by Gemini.
    5. Uses database records as the source of truth.
    """

    unique_candidates = {}

    for item in candidates:

        base_name = normalize_dish_name(
            item["dish"]
        )

        key = (
            item["restaurant_id"],
            base_name
        )

        existing = unique_candidates.get(key)

        if existing is None:
            unique_candidates[key] = item
            continue

        current_rating = existing["rating"] or 0
        new_rating = item["rating"] or 0

        if new_rating > current_rating:
            unique_candidates[key] = item

        elif (
            new_rating == current_rating
            and item["price"] < existing["price"]
        ):
            unique_candidates[key] = item

    ranked = sorted(
        unique_candidates.values(),
        key=lambda item: (
            -(item["rating"] or 0),
            item["price"]
        )
    )

    selection_pool = ranked[:100]

    candidate_ids = [
        item["dish_id"]
        for item in selection_pool
    ]

    if not candidate_ids:
        return []

    prompt = f"""
You are selecting food recommendations for a food ordering application.

USER REQUEST:
{message}

AVAILABLE DISH IDS:
{candidate_ids}

INSTRUCTIONS:

1. Select up to five distinct dish IDs.
2. Choose dishes that best match the user's request.
3. Prefer variety in dish names and food types.
4. Do not select multiple versions of the same base dish
   from the same restaurant.
5. Never select an ID outside the available list.

Return comma-separated numbers only.

Do not return prices, restaurant names, descriptions,
Markdown, explanations or any other text.
"""

    try:
        response = ai_service.generate_response(prompt)

        selected_ids = [
            int(value)
            for value in re.findall(r"\d+", response)
        ]

        valid_ids = set(candidate_ids)

        selected_ids = list(dict.fromkeys(
            dish_id
            for dish_id in selected_ids
            if dish_id in valid_ids
        ))[:5]

        if len(selected_ids) >= 3:

            selected_map = {
                item["dish_id"]: item
                for item in selection_pool
            }

            return [
                selected_map[dish_id]
                for dish_id in selected_ids
            ]

    except Exception:
        logger.exception(
            "Gemini recommendation selection failed."
        )

    return ranked[:5]


# --------------------------------------------------
# FULL-MENU BUDGET COMBINATION CALCULATION
# --------------------------------------------------

def calculate_budget_combination(dishes, budget):
    """
    Find the largest affordable combination from the
    full filtered menu.

    Rules:
    1. All dishes must come from one restaurant.
    2. Duplicate base dishes within a restaurant are removed.
    3. Highest-rated variant is preferred.
    4. Cheaper variant wins when ratings are equal.
    5. Maximize the number of distinct dishes within budget.
    6. Prefer higher spending when dish counts are equal.
    7. Prefer the highest-rated restaurant when dish counts
       and total spending are equal.

    Uses dynamic programming instead of itertools.combinations.
    All monetary calculations use integer paise.
    """

    restaurant_groups = {}

    for dish in dishes:

        restaurant_groups.setdefault(
            dish["restaurant_id"],
            []
        ).append(dish)

    budget_cents = int(round(budget * 100))

    best_combination = []
    best_total_cents = 0
    best_restaurant_rating = -1

    for restaurant_dishes in restaurant_groups.values():

        restaurant_rating = (
            restaurant_dishes[0].get("restaurant_rating") or 0
        )

        unique_dishes = {}

        for dish in restaurant_dishes:

            base_name = normalize_dish_name(
                dish["dish"]
            )

            existing = unique_dishes.get(base_name)

            if existing is None:
                unique_dishes[base_name] = dish
                continue

            current_rating = existing["rating"] or 0
            new_rating = dish["rating"] or 0

            if (
                new_rating > current_rating
                or (
                    new_rating == current_rating
                    and dish["price"] < existing["price"]
                )
            ):
                unique_dishes[base_name] = dish

        dp = {
            0: []
        }

        for dish in unique_dishes.values():

            price_cents = int(
                round(dish["price"] * 100)
            )

            if price_cents <= 0:
                continue

            if price_cents > budget_cents:
                continue

            previous_states = list(dp.items())

            for spent, selected in previous_states:

                new_spent = spent + price_cents

                if new_spent > budget_cents:
                    continue

                new_selection = selected + [dish]

                existing_selection = dp.get(new_spent)

                if (
                    existing_selection is None
                    or len(new_selection) > len(existing_selection)
                ):
                    dp[new_spent] = new_selection

        for spent, selected in dp.items():

            if not selected:
                continue

            selected_count = len(selected)
            best_count = len(best_combination)

            is_better = (
                selected_count > best_count
                or (
                    selected_count == best_count
                    and spent > best_total_cents
                )
                or (
                    selected_count == best_count
                    and spent == best_total_cents
                    and restaurant_rating > best_restaurant_rating
                )
            )

            if is_better:
                best_combination = selected
                best_total_cents = spent
                best_restaurant_rating = restaurant_rating

    return best_combination, best_total_cents / 100


# --------------------------------------------------
# FORMAT GENERAL AI RECOMMENDATIONS
# --------------------------------------------------

def format_recommendations(dishes):
    lines = [
        f"Here are {len(dishes)} individual recommendations "
        "from your available menu:\n"
    ]

    for index, dish in enumerate(dishes, start=1):

        lines.append(
            f"{index}. {dish['dish']} — "
            f"{dish['restaurant']}"
        )

        lines.append(
            f"   Price: ₹{dish['price']:.2f}"
        )

        lines.append(
            f"   Cuisine: {dish['cuisine']}"
        )

        if dish["rating"] is not None:
            lines.append(
                f"   Rating: {dish['rating']} / 5"
            )

        if dish["prep_minutes"] is not None:
            lines.append(
                f"   Preparation time: "
                f"{dish['prep_minutes']} minutes"
            )

        recorded = dish["recorded_allergens"]

        lines.append(
            "   Recorded allergens: "
            + (
                ", ".join(map(str, recorded))
                if recorded
                else "Not specified"
            )
        )

        lines.append("")

    lines.append(
        "\nAllergen information is based on recorded "
        "catalogue data only. It does not guarantee "
        "allergen-free preparation or prevent "
        "cross-contamination."
    )

    lines.append(
        "\nWould you like to explore more recommendations?"
    )

    return "\n".join(lines)


def is_simple_acknowledgement(message):
    """
    Detect short conversational acknowledgements that
    should not trigger another recommendation cycle.
    """

    normalized = re.sub(
        r"[^a-z0-9\s]",
        "",
        message.lower()
    ).strip()

    acknowledgements = {
        "ok", "okay", "ok good", "okay good",
        "good", "great", "thanks", "thank you",
        "got it", "understood", "perfect",
        "nice", "cool", "alright", "all right",
        "sounds good", "fine", "noted"
    }

    return normalized in acknowledgements


def extract_price_constraints(message):
    """
    Extract explicit minimum and maximum dish prices.

    Strict:
      above / over / more than
      below / under / less than

    Inclusive:
      at least / minimum / from
      at most / up to / maximum
    """

    text = message.lower().replace(",", "")

    amount = r"(?:\u20b9|rs\.?|inr)?\s*(\d+(?:\.\d{1,2})?)"

    minimum = None
    maximum = None
    minimum_inclusive = False
    maximum_inclusive = False

    range_match = re.search(
        r"\bbetween\s+" + amount + r"\s+and\s+" + amount,
        text
    )

    if range_match:
        minimum = float(range_match.group(1))
        maximum = float(range_match.group(2))
        minimum_inclusive = True
        maximum_inclusive = True

    else:
        min_match = re.search(
            r"\b(?:above|over|more than|greater than|"
            r"at least|minimum|min(?:imum)? of|from)\s+" + amount,
            text
        )

        max_match = re.search(
            r"\b(?:below|under|less than|fewer than|"
            r"at most|up to|maximum|max(?:imum)? of)\s+" + amount,
            text
        )

        if min_match:
            minimum = float(min_match.group(1))
            minimum_inclusive = min_match.group(0).lower().startswith(
                ("at least", "minimum", "min", "from")
            )

        if max_match:
            maximum = float(max_match.group(1))
            maximum_inclusive = max_match.group(0).lower().startswith(
                ("at most", "up to", "maximum", "max")
            )

    return {
        "minimum": minimum,
        "maximum": maximum,
        "minimum_inclusive": minimum_inclusive,
        "maximum_inclusive": maximum_inclusive
    }


# --------------------------------------------------
# INTENT DETECTION
# --------------------------------------------------

def detect_intent(message):
    """
    Identify the user's request before executing
    the recommendation pipeline.
    """

    message = message.lower()

    if re.search(
        r"allergen|allergy|allergies|"
        r"avoid.*(peanut|milk|dairy|nut|gluten)|"
        r"free from.*(allergen|peanut|milk|dairy)",
        message
    ):
        return "allergen_check"

    if re.search(
        r"preference|dietary|my diet|"
        r"food restriction|vegetarian|vegan|jain",
        message
    ):
        return "preferences"

    if (
        extract_price_constraints(message)["minimum"] is not None
        or extract_price_constraints(message)["maximum"] is not None
    ):
        return "budget"

    if re.search(
        r"budget|afford|maximum number|optimi[sz]e|"
        r"within rs|within ₹|spend|cheapest|most dishes",
        message
    ):
        return "budget"

    if re.search(
        r"highly rated|top rated|best rated|highest rated|"
        r"rating|ratings",
        message
    ):
        return "highly_rated"

    return "recommendations"


# --------------------------------------------------
# FOOD PREFERENCES RESPONSE
# --------------------------------------------------

def format_preferences_response(
    user,
    safe_dishes,
    budget,
    user_city
):

    diet = user.diet or "Not specified"
    registered_allergens = user.allergens or []

    ranked_dishes = sorted(
        safe_dishes,
        key=lambda item: (
            -(item["rating"] or 0),
            -(item["restaurant_rating"] or 0)
        )
    )

    lines = [
        "Here are food recommendations based on your saved dietary preferences:\n",
        f"Dietary preference: {diet}",
        f"City: {user_city}",
        f"Default food budget: ₹{budget:.2f}",
        "",
        "Dietary filtering:",
        f"- Your {diet} preference was applied to the available menu.",
        "- Dishes that did not match your dietary preference were excluded."
    ]

    if registered_allergens:
        lines.extend([
            "",
            "Your registered allergens are also applied as additional catalogue filters:",
            "- " + ", ".join(registered_allergens),
            "- Dishes containing these recorded allergens were excluded.",
            "- Dishes without allergen information were excluded."
        ])
    else:
        lines.append(
            "\nNo allergens are currently registered in your profile."
        )

    lines.append(
        "\nRecommended dishes:"
    )

    for index, dish in enumerate(
        ranked_dishes[:5],
        start=1
    ):

        lines.append(
            f"\n{index}. {dish['dish']} - {dish['restaurant']}"
        )

        lines.append(
            f"   Price: ₹{dish['price']:.2f}"
        )

        if dish["rating"] is not None:
            lines.append(
                f"   Dish rating: {dish['rating']} / 5"
            )

        lines.append(
            "   Recommendation reason: Matches your dietary "
            "filter and passed the available catalogue allergen filters."
        )

    lines.append(
        "\nImportant: These are catalogue-based filters, not a guarantee "
        "that food is allergen-free. Confirm ingredients and preparation "
        "practices directly with the restaurant."
    )

    return "\n".join(lines)


# --------------------------------------------------
# ALLERGEN-AWARE RESPONSE
# --------------------------------------------------

def format_allergen_check_response(
    user,
    safe_dishes,
    budget
):

    registered_allergens = user.allergens or []
    diet = user.diet or "Not specified"

    ranked_dishes = sorted(
        safe_dishes,
        key=lambda item: (
            -(item["rating"] or 0),
            -(item["restaurant_rating"] or 0)
        )
    )

    lines = [
        "Here is your personalized allergen-aware food check:\n",
        f"Dietary preference: {diet}",
        (
            "Registered allergens checked: "
            + (
                ", ".join(registered_allergens)
                if registered_allergens
                else "None registered"
            )
        ),
        f"Default food budget: ₹{budget:.2f}",
        "",
        "How your dishes were filtered:",
        "- Dishes conflicting with your dietary preference were excluded.",
    ]

    if registered_allergens:
        lines.extend([
            "- Dishes containing your registered allergens in the catalogue were excluded.",
            "- Dishes with missing allergen information were excluded.",
        ])
    else:
        lines.append(
            "- No registered allergens were available to filter against."
        )

    lines.append(
        "\nRecommendations passing the available catalogue filters:"
    )

    for index, dish in enumerate(
        ranked_dishes[:5],
        start=1
    ):

        lines.append(
            f"\n{index}. {dish['dish']} - {dish['restaurant']}"
        )

        lines.append(
            f"   Price: ₹{dish['price']:.2f}"
        )

        if dish["rating"] is not None:
            lines.append(
                f"   Dish rating: {dish['rating']} / 5"
            )

        recorded = dish.get("recorded_allergens")

        if dish.get("allergen_info_available"):
            lines.append(
                "   Recorded allergens: "
                + ", ".join(map(str, recorded))
            )
        else:
            lines.append(
                "   Recorded allergens: Not specified"
            )

        lines.append(
            "   Filter result: Passed the available dietary "
            "and recorded-allergen checks."
        )

    lines.append(
        "\nIMPORTANT SAFETY NOTICE:"
    )

    lines.append(
        "These dishes passed catalogue-based filtering only. "
        "This does not establish that they are allergen-free. "
        "Ingredients, preparation practices and cross-contamination "
        "may not be fully recorded. Confirm directly with the "
        "restaurant before ordering."
    )

    return "\n".join(lines)


# --------------------------------------------------
# BUDGET OPTIMIZATION RESPONSE
# --------------------------------------------------

def format_budget_response(safe_dishes, budget):

    combination, total = calculate_budget_combination(
        safe_dishes,
        budget
    )

    lines = [
        "Here is your full-menu budget optimization:",
        f"\nYour available budget: ₹{budget:.2f}"
    ]

    if combination:

        lines.append(
            "\nBest affordable combination from one restaurant:"
        )

        for index, dish in enumerate(
            combination,
            start=1
        ):

            lines.append(
                f"\n{index}. {dish['dish']} - "
                f"{dish['restaurant']}"
            )

            lines.append(
                f"   Price: ₹{dish['price']:.2f}"
            )

        lines.append(
            f"\nTotal: ₹{total:.2f}"
        )

        lines.append(
            f"Remaining budget: ₹{budget - total:.2f}"
        )

        lines.append(
            f"Distinct dishes: {len(combination)}"
        )

    else:

        lines.append(
            "\nNo available combination fits within "
            "your current budget."
        )

    lines.append(
        "\nThe optimizer maximizes the number of distinct "
        "dishes from one restaurant, then prefers the "
        "highest affordable total."
    )

    return "\n".join(lines)


# --------------------------------------------------
# HIGHLY RATED DISHES RESPONSE
# --------------------------------------------------

def format_highly_rated_response(safe_dishes):

    ranked_dishes = sorted(
        safe_dishes,
        key=lambda item: (
            -(item["rating"] or 0),
            -(item["restaurant_rating"] or 0),
            item["price"]
        )
    )

    selected = []
    seen = set()

    for dish in ranked_dishes:

        key = (
            dish["restaurant_id"],
            normalize_dish_name(dish["dish"])
        )

        if key in seen:
            continue

        seen.add(key)
        selected.append(dish)

        if len(selected) == 5:
            break

    lines = [
        "Here are the highest-rated dishes matching "
        "your dietary and allergen restrictions:\n"
    ]

    for index, dish in enumerate(
        selected,
        start=1
    ):

        lines.append(
            f"{index}. {dish['dish']} - "
            f"{dish['restaurant']}"
        )

        lines.append(
            f"   Price: ₹{dish['price']:.2f}"
        )

        lines.append(
            f"   Cuisine: {dish['cuisine']}"
        )

        if dish["rating"] is not None:
            lines.append(
                f"   Dish rating: {dish['rating']} / 5"
            )

        if dish["restaurant_rating"] is not None:
            lines.append(
                f"   Restaurant rating: "
                f"{dish['restaurant_rating']} / 5"
            )

        lines.append("")

    lines.append(
        "Ranked by dish rating, followed by restaurant "
        "rating and price. Only available dishes matching "
        "your saved restrictions are included."
    )

    return "\n".join(lines)


# --------------------------------------------------
# ORDERING-INTENT DETECTION
# --------------------------------------------------

def is_agent_request(message):
    """
    Identify restaurant, menu, cart and order operations
    that should be handled by the MCP agent.
    """

    message = message.lower().strip()

    # Explicit requests to add or order a named dish.
    add_action = re.search(
        r"\b(add|order|buy|get|put|include)\b",
        message
    )

    add_destination = re.search(
        r"\b(cart|basket|order|to my cart|in my cart)\b",
        message
    )

    # Examples: "Add 1 Masala Dosa", "I want 2 Paneer Rolls".
    direct_add = re.search(
        r"^\s*(?:please\s+)?"
        r"(?:add|order|buy|get)\s+"
        r"(?:\d+\s+)?"
        r".{2,}",
        message
    )

    want_dish = re.search(
        r"\b(i want|i need|give me|i would like|"
        r"can i get|could i get)\s+"
        r"(?:\d+\s+)?"
        r".{2,}",
        message
    )

    if (
        (add_action and add_destination)
        or direct_add
        or want_dish
    ):
        return True

    # Existing restaurant and ordering operations.
    if re.search(
        r"\b("
        r"restaurant|restaurants|"
        r"menu|menus|"
        r"cart|checkout|"
        r"order|orders|"
        r"delivery|"
        r"track|tracking|"
        r"cancel"
        r")\b",
        message
    ):
        return True

    # Quantity modification action.
    quantity_action = re.search(
        r"\b("
        r"change|update|set|"
        r"increase|decrease|"
        r"reduce|lower|raise|"
        r"modify"
        r")\b",
        message
    )

    quantity_reference = re.search(
        r"\b("
        r"quantity|qty|"
        r"amount|"
        r"number|"
        r"portions"
        r")\b",
        message
    )

    return bool(quantity_action and quantity_reference)


def is_pending_cart_confirmation(message, history):
    """Route confirmations to MCP when cart confirmation is pending."""

    normalized = re.sub(
        r"[^a-z0-9\s]",
        "",
        message.lower()
    ).strip()

    confirmations = {
        "yes", "yes please", "yeah", "yep",
        "sure", "okay", "ok", "confirm",
        "clear it", "clear my cart",
        "yes clear", "yes clear it",
        "go ahead", "do it"
    }

    if normalized not in confirmations:
        return False

    last_assistant_message = next(
        (
            item.content.lower()
            for item in reversed(history)
            if item.role == "assistant"
        ),
        ""
    )

    pending_phrases = (
        "would you like me to clear your cart",
        "would you like to clear your cart",
        "clear your cart so i can add",
        "clear your cart so you can add",
        "items from another restaurant",
        "cart already contains items from a different restaurant",
        "clear my cart"
    )

    return any(
        phrase in last_assistant_message
        for phrase in pending_phrases
    )


def is_pending_dish_selection(message, history):
    """
    Route numeric replies to the MCP agent only when the
    previous assistant message explicitly requested an option.
    """

    if not re.fullmatch(r"\s*\d{1,2}\s*[.)]?\s*", message):
        return False

    last_assistant_message = next(
        (
            item.content.lower()
            for item in reversed(history)
            if item.role == "assistant"
        ),
        ""
    )

    selection_phrases = (
        "which one would you like",
        "option number",
        "which option",
        "preferred restaurant",
        "preferred option",
        "please let me know your preferred",
        "choose one"
    )

    return any(
        phrase in last_assistant_message
        for phrase in selection_phrases
    )


# --------------------------------------------------
# AI CHAT ENDPOINT
# --------------------------------------------------

@router.post(
    "/chat",
    response_model=AIChatResponse
)
async def chat_with_ai(
    payload: AIChatRequest,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    message = payload.message.strip()

    if is_simple_acknowledgement(message) and not is_pending_cart_confirmation(message, payload.history):
        return AIChatResponse(
            reply="You're welcome! Let me know whenever you'd like more food recommendations or help with your order."
        )

    if not message:

        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty."
        )

    # STEP 1: ROUTE RESTAURANT AND ORDERING ACTIONS
    # The MCP tools use the same JWT already verified by
    # get_current_user. place_order is not exposed to Gemini.

    if (is_agent_request(message) or is_pending_dish_selection(message, payload.history) or is_pending_cart_confirmation(message, payload.history)):

        if credentials is None or not credentials.credentials:
            raise HTTPException(
                status_code=401,
                detail="Authentication token is required."
            )

        try:
            reply = await ai_service.generate_agent_response(
                message=message,
                history=payload.history,
                token=credentials.credentials
            )

            if isinstance(reply, dict):
                return AIChatResponse(**reply)

            return AIChatResponse(reply=reply)

        except Exception:
            logger.exception(
                "Gemini MCP agent request failed for user %s.",
                current_user.id
            )

            raise HTTPException(
                status_code=502,
                detail=(
                    "Twiggy Genie couldn't complete that request "
                    "right now. Please try again."
                )
            )

    # STEP 2: IDENTIFY EXISTING RECOMMENDATION INTENT

    intent = detect_intent(message)

    # STEP 3: VALIDATE USER CITY

    available_cities = db.scalars(
        select(Restaurant.city)
        .where(Restaurant.is_open.is_(True))
        .distinct()
    ).all()

    available_cities = sorted({
        city.strip()
        for city in available_cities
        if city and city.strip()
    })

    user_city = (
        current_user.city or ""
    ).strip()

    if not user_city:

        return AIChatResponse(
            reply=(
                "Your city isn't set in your profile yet. "
                "Please update your city in My Profile."
            )
        )

    city_exists = any(
        city.lower() == user_city.lower()
        for city in available_cities
    )

    if not city_exists:

        return AIChatResponse(
            reply=(
                f"Twiggy Genie currently doesn't have "
                f"restaurant availability in {user_city}. "
                f"Supported cities: "
                f"{', '.join(available_cities)}."
            )
        )

    # STEP 4: APPLY DIETARY AND ALLERGEN RESTRICTIONS

    user_allergens = normalize_allergens(
        current_user.allergens
    )

    # STEP 5: FETCH AVAILABLE DISHES IN USER'S CITY

    statement = (
        select(Dish, Restaurant)
        .join(
            Restaurant,
            Dish.restaurant_id == Restaurant.id
        )
        .where(
            Dish.is_available.is_(True),
            Restaurant.is_open.is_(True),
            Restaurant.city.ilike(user_city)
        )
    )

    results = db.execute(statement).all()

    safe_dishes = filter_safe_dishes(
        results=results,
        user_diet=current_user.diet,
        user_allergens=user_allergens
    )

    # STEP 5A: APPLY EXPLICIT USER PRICE CONSTRAINTS

    price_constraints = extract_price_constraints(message)

    has_price_constraint = (
        price_constraints["minimum"] is not None
        or price_constraints["maximum"] is not None
    )

    if has_price_constraint:
        safe_dishes = [
            dish for dish in safe_dishes
            if (
                price_constraints["minimum"] is None
                or (
                    dish["price"] >= price_constraints["minimum"]
                    if price_constraints["minimum_inclusive"]
                    else dish["price"] > price_constraints["minimum"]
                )
            )
            and (
                price_constraints["maximum"] is None
                or (
                    dish["price"] <= price_constraints["maximum"]
                    if price_constraints["maximum_inclusive"]
                    else dish["price"] < price_constraints["maximum"]
                )
            )
        ]

        if not safe_dishes:
            minimum = price_constraints["minimum"]
            maximum = price_constraints["maximum"]

            if minimum is not None and maximum is not None:
                requested_range = f"\u20b9{minimum:g} to \u20b9{maximum:g}"
            elif minimum is not None:
                operator = ">=" if price_constraints["minimum_inclusive"] else ">"
                requested_range = f"{operator} \u20b9{minimum:g}"
            else:
                operator = "<=" if price_constraints["maximum_inclusive"] else "<"
                requested_range = f"{operator} \u20b9{maximum:g}"

            return AIChatResponse(
                reply=(
                    f"I couldn't find any available dishes priced "
                    f"{requested_range} that also match your saved "
                    f"dietary preferences and allergen filters. "
                    "I haven't substituted cheaper dishes."
                )
            )

    if not safe_dishes:

        return AIChatResponse(
            reply=(
                "I couldn't find available dishes matching "
                "your dietary preferences and recorded "
                "allergen restrictions. You may need to "
                "review your profile restrictions or try "
                "again later."
            )
        )

    # STEP 6: GET USER'S DEFAULT BUDGET

    budget = max(
        0.0,
        float(current_user.default_budget or 0)
    )

    # STEP 7: HANDLE FOOD PREFERENCES

    if intent == "preferences":

        reply = format_preferences_response(
            user=current_user,
            safe_dishes=safe_dishes,
            budget=budget,
            user_city=user_city
        )

        return AIChatResponse(
            reply=reply
        )

    # STEP 8: HANDLE EXPLICIT ALLERGEN CHECKS

    if intent == "allergen_check":

        reply = format_allergen_check_response(
            user=current_user,
            safe_dishes=safe_dishes,
            budget=budget
        )

        return AIChatResponse(
            reply=reply
        )

    # STEP 9: HANDLE BUDGET OPTIMIZATION

    if intent == "budget" and not has_price_constraint:

        reply = format_budget_response(
            safe_dishes=safe_dishes,
            budget=budget
        )

        return AIChatResponse(
            reply=reply
        )

    # STEP 10: HANDLE HIGHLY RATED DISHES

    if intent == "highly_rated":

        reply = format_highly_rated_response(
            safe_dishes=safe_dishes
        )

        return AIChatResponse(
            reply=reply
        )

    # STEP 11: GENERAL AI RECOMMENDATIONS

    recommendations = select_recommendations(
        candidates=safe_dishes,
        message=message
    )

    if not recommendations:

        return AIChatResponse(
            reply=(
                "I couldn't find suitable recommendations "
                "right now."
            )
        )

    reply = format_recommendations(
        dishes=recommendations
    )

    return AIChatResponse(
        reply=reply
    )
