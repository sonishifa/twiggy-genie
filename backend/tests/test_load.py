from concurrent.futures import ThreadPoolExecutor

import httpx2


def test_many_simultaneous_shoppers_are_all_served(live_server, eval_token):
    """More requests than database connections must queue instead of blocking each other."""
    headers = {"Authorization": f"Bearer {eval_token()}"}

    with httpx2.Client(base_url=live_server, headers=headers, timeout=5) as http:

        def read_menu(_):
            return http.get("/api/restaurants/R001/menu").status_code

        with ThreadPoolExecutor(80) as shoppers:
            assert set(shoppers.map(read_menu, range(240))) == {200}
