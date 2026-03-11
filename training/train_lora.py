import os
import argparse
import torch
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from PIL import Image
from diffusers import (
    StableDiffusionPipeline, 
    DDPMScheduler, 
    AutoencoderKL, 
    UNet2DConditionModel, 
    TextEncoder
)
from transformers import CLIPTokenizer, CLIPTextModel
from peft import LoraConfig, get_peft_model, PeftModel
from tqdm import tqdm
import torch.nn.functional as F

class HandwritingDataset(Dataset):
    def __init__(self, data_dir, tokenizer, size=1024, trigger_word="safar_handwriting"):
        self.data_dir = data_dir
        self.tokenizer = tokenizer
        self.size = size
        self.trigger_word = trigger_word
        self.image_paths = [os.path.join(data_dir, f) for f in os.listdir(data_dir) if f.endsWith(".png")]
        
        self.transform = transforms.Compose([
            transforms.Resize((size, size)),
            transforms.ToTensor(),
            transforms.Normalize([0.5], [0.5]) # Grayscale normalization
        ])

    def __len__(self):
        return len(self.image_paths)

    def __getitem__(self, idx):
        img_path = self.image_paths[idx]
        image = Image.open(img_path).convert("L") # Ensure grayscale
        image = self.transform(image)
        
        # Simple caption: just the trigger word for now
        # In a more advanced version, we'd use OCR to get the actual text
        caption = f"a photo of {self.trigger_word}"
        input_ids = self.tokenizer(
            caption, 
            padding="max_length", 
            truncation=True, 
            max_length=self.tokenizer.model_max_length, 
            return_tensors="pt"
        ).input_ids[0]
        
        return {"pixel_values": image, "input_ids": input_ids}

def train_lora(args):
    # Set device
    device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    print(f"Starting training on {device}...")

    # Load components
    tokenizer = CLIPTokenizer.from_pretrained(args.model_id, subfolder="tokenizer")
    text_encoder = CLIPTextModel.from_pretrained(args.model_id, subfolder="text_encoder").to(device)
    vae = AutoencoderKL.from_pretrained(args.model_id, subfolder="vae").to(device)
    unet = UNet2DConditionModel.from_pretrained(args.model_id, subfolder="unet").to(device)
    noise_scheduler = DDPMScheduler.from_pretrained(args.model_id, subfolder="scheduler")

    # Freeze base components
    vae.requires_grad_(False)
    text_encoder.requires_grad_(False)
    unet.requires_grad_(False)

    # Setup LoRA
    lora_config = LoraConfig(
        r=args.lora_rank,
        lora_alpha=args.lora_alpha,
        target_modules=["to_k", "to_q", "to_v", "to_out.0"],
        lora_dropout=0.1,
        bias="none",
    )
    unet = get_peft_model(unet, lora_config)

    # Dataset & DataLoader
    dataset = HandwritingDataset(args.data_dir, tokenizer, size=args.resolution)
    train_dataloader = DataLoader(dataset, batch_size=args.batch_size, shuffle=True)

    # Optimizer
    optimizer = torch.optim.AdamW(unet.parameters(), lr=args.learning_rate)

    # Training Loop
    unet.train()
    for epoch in range(args.epochs):
        progress_bar = tqdm(train_dataloader, desc=f"Epoch {epoch}")
        for batch in progress_bar:
            optimizer.zero_grad()
            
            # Encode images to latents
            pixel_values = batch["pixel_values"].to(device)
            # Duplicate grayscale to 3 channels for base SD if needed, 
            # but SD-v1.5 expects 3 channel input for VAE.
            # Convert to RGB (3 channel)
            pixel_values = pixel_values.repeat(1, 3, 1, 1)
            
            latents = vae.encode(pixel_values).latent_dist.sample()
            latents = latents * 0.18215

            # Sample noise
            noise = torch.randn_like(latents)
            timesteps = torch.randint(0, noise_scheduler.config.num_train_timesteps, (latents.shape[0],), device=device).long()
            noisy_latents = noise_scheduler.add_noise(latents, noise, timesteps)

            # Get text conditioning
            encoder_hidden_states = text_encoder(batch["input_ids"].to(device))[0]

            # Predict noise
            model_pred = unet(noisy_latents, timesteps, encoder_hidden_states).sample

            # Compute loss
            loss = F.mse_loss(model_pred.float(), noise.float(), reduction="mean")
            loss.backward()
            optimizer.step()
            
            progress_bar.set_postfix({"loss": loss.item()})

    # Save LoRA weights
    os.makedirs(args.output_dir, exist_ok=True)
    unet.save_pretrained(args.output_dir)
    print(f"Training complete. LoRA saved to {args.output_dir}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model_id", type=str, default="runwayml/stable-diffusion-v1-5")
    parser.add_argument("--data_dir", type=str, required=True)
    parser.add_argument("--output_dir", type=str, default="models/handwriting_lora")
    parser.add_argument("--resolution", type=int, default=1024)
    parser.add_argument("--batch_size", type=int, default=1)
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--learning_rate", type=float, default=1e-4)
    parser.add_argument("--lora_rank", type=int, default=8)
    parser.add_argument("--lora_alpha", type=int, default=32)
    
    args = parser.parse_args()
    train_lora(args)
