from app.llm.factory import LLMFactory


def main():
    print("=" * 60)
    print("Gemini LLM Smoke Test")
    print("=" * 60)

    llm = LLMFactory.create()
    print(f"Provider : {llm.provider_name}")

    response = llm.invoke(
        system_prompt='You are a JSON generator. Return ONLY valid JSON. {"message": "...", "status": "success"}',
        user_prompt="Say hello to Satya.",
    )

    assert response is not None, "Response is None"
    assert isinstance(response, dict), "Response is not a dictionary"
    assert "message" in response, "'message' key missing"
    assert "status" in response, "'status' key missing"
    assert response["status"] == "success"

    print("\nResponse")
    print(response)
    print("\nSmoke Test Passed")


if __name__ == "__main__":
    main()
