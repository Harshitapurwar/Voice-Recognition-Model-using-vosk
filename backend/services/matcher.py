

# import pickle
# import numpy as np
# from sklearn.metrics.pairwise import cosine_similarity
# from database.db import get_connection

# THRESHOLD = 0.80

# def find_match(new_embedding):
#     conn = get_connection()
#     cursor = conn.cursor()

#     cursor.execute("SELECT name, embedding_list FROM users")
#     users = cursor.fetchall()

#     if not users:
#         conn.close()
#         return None, 0   # ✅ IMPORTANT

#     best_score = 0
#     best_user = None

#     for name, blob in users:
#         stored_embeddings = pickle.loads(blob)

#         # ensure list
#         if not isinstance(stored_embeddings, list):
#             stored_embeddings = [stored_embeddings]

#         scores = []

#         for emb in stored_embeddings:
#             emb = np.array(emb).reshape(1, -1)
#             new_emb = np.array(new_embedding).reshape(1, -1)

#             score = cosine_similarity(new_emb, emb)[0][0]
#             scores.append(score)

#         user_score = sum(scores) / len(scores)

#         print(f"{name}: {user_score:.2f}")

#         if user_score > best_score:
#             best_score = user_score
#             best_user = name

#     conn.close()

#     print(f"FINAL → {best_user}, score: {best_score:.2f}")

#     # ✅ ALWAYS RETURN TUPLE
#     if best_score >= THRESHOLD:
#         return best_user, best_score
#     else:
#         return None, best_score

import pickle
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from database.db import get_connection

# 🔥 Tunable parameters
MIN_ACCEPT_THRESHOLD = 0.65      # below this → unknown
LOW_CONFIDENCE_MARGIN = 0.08     # difference between best & second


def find_match(new_embedding):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT name, embedding_list FROM users")
    users = cursor.fetchall()

    # ❌ No users in DB
    if not users:
        conn.close()
        return None

    scores_dict = {}

    # 🔍 Compare with all users
    for name, blob in users:
        stored_embeddings = pickle.loads(blob)

        # ensure list
        if not isinstance(stored_embeddings, list):
            stored_embeddings = [stored_embeddings]

        scores = []

        for emb in stored_embeddings:
            emb = np.array(emb).reshape(1, -1)
            new_emb = np.array(new_embedding).reshape(1, -1)

            score = cosine_similarity(new_emb, emb)[0][0]
            scores.append(score)

        # 🔥 Use average (more stable than max)
        user_score = sum(scores) / len(scores)
        scores_dict[name] = user_score

        print(f"{name}: {user_score:.2f}")

    conn.close()

    # 🔥 Sort users by score
    sorted_users = sorted(scores_dict.items(), key=lambda x: x[1], reverse=True)

    best_user, best_score = sorted_users[0]

    # handle second best
    second_user, second_score = (None, 0)
    if len(sorted_users) > 1:
        second_user, second_score = sorted_users[1]

    print(f"\n🏆 Best: {best_user} ({best_score:.2f})")
    print(f"🥈 Second: {second_user} ({second_score:.2f})")

    diff = best_score - second_score
    print(f"📊 Difference: {diff:.2f}")

    # ❌ Reject only if VERY low score
    if best_score < MIN_ACCEPT_THRESHOLD:
        print("❌ Rejected: Too low score")
        return None, best_score, "LOW"

    # ⚠️ Low confidence (but still accept)
    if diff < LOW_CONFIDENCE_MARGIN:
        print("⚠️ Low confidence match")
        return best_user, best_score, "LOW"

    # ✅ Strong match
    print("✅ Accepted (High confidence)")
    return best_user, best_score, "HIGH"