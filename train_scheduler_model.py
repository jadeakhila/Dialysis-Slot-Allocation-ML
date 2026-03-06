import pandas as pd
from sklearn.tree import DecisionTreeClassifier
import joblib

# Example dummy data
data = pd.DataFrame({
    'days_since_last_dialysis': [1, 2, 3, 4, 5, 6, 7],
    'urgency_score': [9, 8, 7, 6, 5, 4, 3],
    'slot_time': [10, 10, 11, 11, 12, 12, 1],  # hour
    'machine_no': [2, 2, 3, 3, 4, 4, 5]
})

# Train decision tree
X = data[['days_since_last_dialysis', 'urgency_score']]
y_time = data['slot_time']
y_machine = data['machine_no']

model_time = DecisionTreeClassifier().fit(X, y_time)
model_machine = DecisionTreeClassifier().fit(X, y_machine)

# Save models
joblib.dump(model_time, 'model_time.pkl')
joblib.dump(model_machine, 'model_machine.pkl')

print("✅ ML scheduler models trained and saved!")
