"""Trainable research encoder, not integrated into safety decisions."""
import torch
from torch import nn
class SiameseNetwork(nn.Module):
    def __init__(self,input_dim,hidden_dim=128,embedding_dim=64):
        super().__init__();self.encoder=nn.Sequential(nn.Linear(input_dim,hidden_dim),nn.ReLU(),nn.Linear(hidden_dim,embedding_dim))
    def forward(self,a,b):
        u=nn.functional.normalize(self.encoder(a),dim=-1);v=nn.functional.normalize(self.encoder(b),dim=-1);return (u*v).sum(-1)
