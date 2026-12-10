import json
import os

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from dotenv import load_dotenv

from recipes.models import Recipe
from .forms import RecipePromptForm

load_dotenv()

# Model used for both the recipe and the nutrition breakdown. Override with OPENAI_MODEL.
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


def get_client():
    """Returns an OpenAI client, or None when no API key is configured.

    Without a key the rest of the site (accounts, saved recipes, standard
    recipes) still works; only AI generation is switched off.
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
    import openai
    return openai.OpenAI(api_key=api_key)


# 🚨 AI Recipe Generation Logic
def generate_few_shot_recipe_chat(client, user_prompt: str) -> dict:
    messages_ = [
        {
            "role": "system",
            "content": (
                "You are a helpful chef AI assistant. "
                "Respond only with a JSON object with the keys: "
                "title (string), ingredients (list of strings), "
                "instructions (list of strings) and estimated_time (string)."
            ),
        },
        {"role": "user", "content": user_prompt},
    ]

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages_,
            max_tokens=600,
            temperature=0.7,
            response_format={"type": "json_object"},
        )
        return json.loads(response.choices[0].message.content.strip())
    except Exception as e:
        return {"error": f"Failed to generate recipe: {e}"}


def nutrition_breakdown(client, ingredients_text: str) -> str:
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": "You are a helpful nutritional assistant."},
                {
                    "role": "user",
                    "content": (
                        "Give a short nutritional breakdown (calories, protein, fat, carbs) "
                        f"for these ingredients: {ingredients_text}"
                    ),
                },
            ],
            max_tokens=300,
            temperature=0.6,
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return ""


def generate_recipe(request):
    client = get_client()
    ai_enabled = client is not None

    if request.method == 'POST':
        form = RecipePromptForm(request.POST)
        if not ai_enabled:
            messages.error(request, "AI recipe generation is switched off on this demo (no OpenAI API key configured).")
            return render(request, 'ai_integration/generate_recipe.html', {'form': form, 'ai_enabled': False})

        if form.is_valid():
            recipe_data = generate_few_shot_recipe_chat(client, form.cleaned_data['prompt'])

            if "error" in recipe_data or not recipe_data.get("title"):
                messages.error(request, recipe_data.get("error", "The AI did not return a recipe. Please try again."))
                return render(request, 'ai_integration/generate_recipe.html', {'form': form, 'ai_enabled': True})

            if isinstance(recipe_data.get("instructions"), str):
                recipe_data["instructions"] = recipe_data["instructions"].split("\n")
            if isinstance(recipe_data.get("ingredients"), str):
                recipe_data["ingredients"] = [i.strip() for i in recipe_data["ingredients"].split(",") if i.strip()]

            # 📦 Nutritional breakdown
            ingredients_text = ', '.join(recipe_data.get('ingredients', []))
            recipe_data["nutrition"] = nutrition_breakdown(client, ingredients_text)

            # Text for the "Read aloud" button, which uses the browser's own speech engine.
            speech_text = (
                f"{recipe_data['title']}. Ingredients: {ingredients_text}. "
                f"Instructions: {' '.join(recipe_data.get('instructions', []))}. "
                f"Estimated time: {recipe_data.get('estimated_time', '')}."
            )

            return render(request, 'ai_integration/generated_recipe.html', {
                'recipe': recipe_data,
                'speech_text': speech_text,
            })
    else:
        form = RecipePromptForm()

    return render(request, 'ai_integration/generate_recipe.html', {'form': form, 'ai_enabled': ai_enabled})


@login_required
def save_ai_recipe(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        ingredients = request.POST.get('ingredients')
        instructions = request.POST.get('instructions')

        Recipe.objects.create(
            user=request.user,
            title=title,
            ingredients=ingredients,
            instructions=instructions
        )
        messages.success(request, "✅ AI recipe saved successfully!")
        return redirect('dashboard')
    return redirect('generate_recipe')
