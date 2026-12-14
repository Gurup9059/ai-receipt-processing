
import paddle

print("STEP 1: Paddle imported", flush=True)

print("Paddle version:", paddle.__version__, flush=True)

print("STEP 2: Creating tensor", flush=True)

x = paddle.to_tensor([1.0, 2.0, 3.0])

print("STEP 3: Tensor created", flush=True)

y = x * 2

print("STEP 4: Calculation completed", flush=True)
print("Result:", y.numpy(), flush=True)
