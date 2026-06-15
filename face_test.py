from deepface import DeepFace

result = DeepFace.verify(
    img1_path="faces/photo1.jpg",
    img2_path="faces/photo2.jpg",
    model_name="ArcFace"
)

print(result)