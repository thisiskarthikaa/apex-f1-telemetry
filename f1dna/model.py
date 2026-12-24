import numpy as np, torch
from torch import nn
from . import config as C

class DriverCNN(nn.Module):
    def __init__(self,channels,classes):
        super().__init__()
        def block(i,o,k): return nn.Sequential(nn.Conv1d(i,o,k,padding=k//2),nn.BatchNorm1d(o),nn.ReLU(),nn.MaxPool1d(2))
        self.body=nn.Sequential(block(channels,32,7),block(32,64,5),block(64,128,5),block(128,128,3),
            nn.AdaptiveAvgPool1d(8),nn.Flatten(),nn.Dropout(.4),nn.Linear(1024,128),nn.ReLU(),nn.Linear(128,classes))
    def forward(self,x): return self.body(x)

def predict(ck,X):
    """Probabilities [N,classes] from a loaded checkpoint."""
    ch=ck["channels"]; net=DriverCNN(len(ch),len(ck["classes"])); net.load_state_dict(ck["state"]); net.eval()
    x=torch.tensor(np.asarray(X)[:,ch])
    x=(x-ck["mean"])/ck["std"]
    with torch.no_grad(): return torch.cat([net(b).softmax(1) for b in x.split(512)]).numpy()

def load_checkpoint():
    p=C.ART/"model.pt"
    return torch.load(p,map_location="cpu",weights_only=True) if p.exists() else None
